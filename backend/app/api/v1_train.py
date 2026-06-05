import os
import re
import sys
import glob
import shutil
import csv
import threading
from collections import deque
from typing import List

import cv2
import numpy as np

from fastapi import APIRouter, Depends, HTTPException, BackgroundTasks
from fastapi.responses import FileResponse
from pydantic import BaseModel
from ultralytics import YOLO

from sqlalchemy.orm import Session
from sqlalchemy import select
from app.api.v1_auth import get_current_user
from app.db.models import User, ImageRecord, AuditLog, ImageStatus, UserRole
from app.db.database import DATA_DIR, get_db, SessionLocal
from app.engine.data_pipeline import run_augmentation_pipeline, register_augmented_assets, sync_augmented_assets, AUGMENT_STATE
from app.engine.unet_dataset import export_unet_training_dataset
from app.engine.unet_inference import UNetInferenceEngine
from app.engine.unet_train import UNET_DEPLOYED_WEIGHT, UNET_STATUS, train_unet
from app.engine.yolo_sahi import YoloSahiEngine
from app.core.config import settings

router = APIRouter()

# 锁定文件路径
YOLO_DATASET_DIR = os.path.join(DATA_DIR, "yolo_dataset")
RUNS_DIR = os.path.join(os.getcwd(), "runs", "segment", "industrial_runs")

# 全局状态锁（防止多人同时点击训练爆显存）
TRAINING_STATUS = {"is_training": False, "progress": "idle", "cancel": False, "candidate_path": ""}

# 训练日志捕获
TRAIN_LOGS = deque(maxlen=500)
TRAIN_LOG_LOCK = threading.Lock()
_original_stdout = sys.stdout


class TeeStream:
    """同时写入 stdout 和日志缓冲"""
    def __init__(self):
        pass

    def write(self, text):
        _original_stdout.write(text)
        if text.strip():
            with TRAIN_LOG_LOCK:
                TRAIN_LOGS.append(text.rstrip())
        return len(text)

    def flush(self):
        _original_stdout.flush()

class AugmentRequest(BaseModel):
    selected_ids: List[int] = [] # 允许前端传一个ID列表


class UNetTrainRequest(BaseModel):
    selected_ids: List[int] = []


def _require_auditor(current_user: User = Depends(get_current_user)) -> User:
    if current_user.role not in (UserRole.AUDITOR, UserRole.ADMIN):
        raise HTTPException(status_code=403, detail="权限不足：仅限审计员或管理员")
    return current_user


def _run_augment_task(selected_ids, auditor_id):
    """在后台线程中执行增强任务"""
    try:
        AUGMENT_STATE["cancel"] = False
        base_count, aug_count = run_augmentation_pipeline(multiply_factor=20, selected_ids=selected_ids)
        AUGMENT_STATE["msg"] = f"数据引擎执行完毕！基准资产 {base_count} 件，增强数据 {aug_count} 件"
        # 将增强资产注册到数据库（业务员=审计员）
        batch_id = AUGMENT_STATE.get("aug_batch_id", "")
        register_augmented_assets(auditor_id, batch_id)
    except ValueError as ve:
        AUGMENT_STATE["log"].append(f"错误: {str(ve)}")
        AUGMENT_STATE["is_running"] = False
    except Exception as e:
        import traceback
        traceback.print_exc()
        AUGMENT_STATE["log"].append(f"增强流水线崩溃: {str(e)}")
        AUGMENT_STATE["is_running"] = False


@router.post("/augment")
async def augment_dataset(req: AugmentRequest, background_tasks: BackgroundTasks, current_user: User = Depends(get_current_user)):
    """触发离线数据增强（异步，可通过 /augment/status 轮询进度）"""
    if TRAINING_STATUS["is_training"]:
        raise HTTPException(status_code=400, detail="模型正在训练中，禁止修改底层数据！")
    if AUGMENT_STATE["is_running"]:
        raise HTTPException(status_code=400, detail="数据增强任务已在运行中")

    # 重置状态
    AUGMENT_STATE["is_running"] = False
    AUGMENT_STATE["progress"] = 0
    AUGMENT_STATE["total"] = 0
    AUGMENT_STATE["current"] = 0
    AUGMENT_STATE["current_file"] = ""
    AUGMENT_STATE["cancel"] = False
    AUGMENT_STATE["log"] = []
    AUGMENT_STATE["msg"] = ""
    AUGMENT_STATE["aug_batch_id"] = ""

    background_tasks.add_task(_run_augment_task, selected_ids=req.selected_ids, auditor_id=current_user.id)
    return {"msg": "数据增强引擎已启动", "status": "running"}


@router.get("/augment/status")
async def get_augment_status():
    """查询数据增强任务进度"""
    return {
        "is_running": AUGMENT_STATE["is_running"],
        "progress": AUGMENT_STATE.get("progress", 0),
        "total": AUGMENT_STATE.get("total", 0),
        "current": AUGMENT_STATE.get("current", 0),
        "current_file": AUGMENT_STATE.get("current_file", ""),
        "log": AUGMENT_STATE.get("log", [])[-10:],
        "msg": AUGMENT_STATE.get("msg", "")
    }


@router.post("/augment/cancel")
async def cancel_augment(current_user: User = Depends(get_current_user)):
    """取消正在运行的数据增强任务"""
    if not AUGMENT_STATE["is_running"]:
        return {"msg": "当前没有正在运行的增强任务"}
    AUGMENT_STATE["cancel"] = True
    AUGMENT_STATE["log"].append("收到取消信号，正在安全终止...")
    return {"msg": "取消指令已发送，将在当前图片处理完毕后安全停止"}


@router.get("/aug-preview")
async def get_augmentation_preview(db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    """获取最近一次数据增强产生的资产列表（从数据库快速查询）"""
    # 同步：确保目录下所有增强图片都已入库
    sync_augmented_assets(current_user.id)

    batch_id = AUGMENT_STATE.get("aug_batch_id", "")
    if batch_id:
        prefix = f"AUG-{batch_id}-"
        records = db.execute(
            select(ImageRecord).where(ImageRecord.batch_number.like(f"{prefix}%"))
        ).scalars().all()
    else:
        # 没有最近批次ID，返回所有增强资产
        records = db.execute(
            select(ImageRecord).where(ImageRecord.batch_number.like("AUG-%"))
        ).scalars().all()

    # 获取用户映射
    from app.db.models import User as UserModel
    users = {u.id: u.username for u in db.execute(select(UserModel)).scalars().all()}

    results = []
    for r in records:
        # 从 part_model 解析缺陷统计
        part = r.part_model or ""
        pore_count = 0
        crack_count = 0
        m = re.search(r'气孔:(\d+)', part)
        if m:
            pore_count = int(m.group(1))
        m = re.search(r'裂缝:(\d+)', part)
        if m:
            crack_count = int(m.group(1))

        results.append({
            "id": r.id,
            "batch_number": r.batch_number,
            "part_model": r.part_model,
            "status": r.status.value,
            "created_at": r.created_at.strftime("%Y-%m-%d %H:%M"),
            "operator": users.get(r.uploader_id, "未知"),
            "auditor": users.get(r.uploader_id, "未知"),
            "pore_count": pore_count,
            "crack_count": crack_count,
            "defect_count": pore_count + crack_count
        })

    return {"data": results, "total": len(results)}


def run_yolo_training():
    """YOLO微调的后台阻塞型任务   微调 -> 收割 -> 热部署"""
    global TRAINING_STATUS
    yaml_path = os.path.join(YOLO_DATASET_DIR, "dataset.yaml")

    if not os.path.exists(yaml_path):
        TRAINING_STATUS["is_training"] = False
        TRAINING_STATUS["progress"] = "error: dataset missing"
        return

    # 挂载日志捕获
    sys.stdout = TeeStream()
    try:
        # 1.启动微调
        model_path = settings.YOLO_BASE_WEIGHT
        model = YOLO(model_path)

        # 注册回调：每个 epoch 结束检查取消信号
        def on_epoch_end(trainer):
            if TRAINING_STATUS.get("cancel"):
                trainer.stop = True
                print("[MLOps] 收到终止信号，训练将在本 epoch 结束后安全停止")

        model.add_callback("on_train_epoch_end", on_epoch_end)

        model.train(
            data=yaml_path,
            epochs=settings.TRAIN_EPOCHS,
            imgsz=settings.TRAIN_IMGSZ,
            batch=settings.TRAIN_BATCH,
            project=settings.TRAIN_PROJECT,
            name=settings.TRAIN_NAME,
            exist_ok=False,
            workers=settings.TRAIN_WORKERS,
            patience=settings.TRAIN_PATIENCE
        )
        # 2.智能收割
        if TRAINING_STATUS.get("cancel"):
            print("⚠️ [MLOps] 训练已被用户终止，仍收割当前最佳权重...")
        else:
            print("🌾 [MLOps] 训练结束，正在收割最佳权重...")
        # 动态寻找最新生成的训练文件夹
        subdirs = sorted(glob.glob(os.path.join(RUNS_DIR, "defect_seg*")), key=os.path.getmtime, reverse=True)
        if not subdirs:
            raise ValueError("无法找到训练输出目录")

        latest_run = subdirs[0]
        best_pt_path = os.path.join(latest_run, "weights", "best.pt")

        if not os.path.exists(best_pt_path):
            raise ValueError(f"训练可能崩溃，未找到 {best_pt_path}")

        # 3.记录候选权重路径（不自动部署，等待审计员测试验收）
        TRAINING_STATUS["candidate_path"] = best_pt_path
        print(f"📦 [MLOps] 候选权重已就绪: {best_pt_path}")
        print("⏳ [MLOps] 等待审计员测试验收后部署...")

        TRAINING_STATUS["progress"] = "cancelled" if TRAINING_STATUS.get("cancel") else "completed"
        if TRAINING_STATUS["progress"] == "completed":
            print("🎉 [MLOps] 训练完成！请前往模型验收面板测试新模型。")
    except Exception as e:
        TRAINING_STATUS["progress"] = f"error: {str(e)}"
    finally:
        TRAINING_STATUS["is_training"] = False
        sys.stdout = _original_stdout


@router.post("/start")
async def start_training(background_tasks: BackgroundTasks, current_user: User = Depends(get_current_user)):
    """异步触发模型微调"""
    global TRAINING_STATUS
    if TRAINING_STATUS["is_training"]:
        return {"msg": "训练任务已在后台运行中，请勿重复点击"}

    TRAINING_STATUS["is_training"] = True
    TRAINING_STATUS["progress"] = "training"
    TRAINING_STATUS["cancel"] = False
    TRAIN_LOGS.clear()

    # 将吃算力的训练任务抛给后台线程，立即返回给前端200 OK
    background_tasks.add_task(run_yolo_training)
    return {"msg": "算力引擎已点火，YOLO 领域自适应微调开始！"}


@router.post("/stop")
async def stop_training(current_user: User = Depends(get_current_user)):
    """安全终止训练（当前 epoch 结束后停止）"""
    if not TRAINING_STATUS["is_training"]:
        return {"msg": "当前没有正在运行的训练任务"}
    TRAINING_STATUS["cancel"] = True
    return {"msg": "终止指令已发送，训练将在当前 epoch 结束后安全停止"}


@router.post("/unet/export")
async def export_unet_dataset_api(req: UNetTrainRequest, current_user: User = Depends(get_current_user)):
    """导出 U-Net 语义分割数据集。"""
    try:
        summary = export_unet_training_dataset(selected_ids=req.selected_ids or None)
        return {"msg": "U-Net 数据集导出完成", **summary}
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.post("/unet/start")
async def start_unet_training(req: UNetTrainRequest, background_tasks: BackgroundTasks, current_user: User = Depends(_require_auditor)):
    """异步触发 U-Net 语义分割训练。"""
    if TRAINING_STATUS["is_training"] or UNET_STATUS["is_training"]:
        raise HTTPException(status_code=400, detail="已有训练任务正在运行，请等待完成")
    if AUGMENT_STATE["is_running"]:
        raise HTTPException(status_code=400, detail="数据增强任务正在运行，请等待增强完成后再训练")
    background_tasks.add_task(train_unet, selected_ids=req.selected_ids or None)
    return {"msg": "U-Net 训练任务已启动"}


@router.post("/unet/stop")
async def stop_unet_training(current_user: User = Depends(_require_auditor)):
    """安全终止 U-Net 训练。"""
    if not UNET_STATUS["is_training"]:
        return {"msg": "当前没有正在运行的 U-Net 训练任务"}
    UNET_STATUS["cancel"] = True
    return {"msg": "U-Net 终止指令已发送"}


@router.get("/unet/status")
async def get_unet_training_status(current_user: User = Depends(get_current_user)):
    candidate_path = UNET_STATUS.get("candidate_path", "")
    return {
        "status": UNET_STATUS["is_training"],
        "progress": UNET_STATUS["progress"],
        "current_epoch": UNET_STATUS["current_epoch"],
        "total_epochs": UNET_STATUS["total_epochs"],
        "metrics": UNET_STATUS.get("metrics"),
        "has_candidate": bool(candidate_path and os.path.exists(candidate_path)),
        "run_dir": UNET_STATUS.get("run_dir", ""),
    }


@router.get("/unet/logs")
async def get_unet_training_logs(current_user: User = Depends(get_current_user)):
    return {"logs": UNET_STATUS.get("log", [])}


@router.post("/unet/deploy")
async def deploy_unet_candidate(db: Session = Depends(get_db), current_user: User = Depends(_require_auditor)):
    candidate_path = UNET_STATUS.get("candidate_path", "")
    if not candidate_path or not os.path.exists(candidate_path):
        raise HTTPException(status_code=400, detail="没有可用的 U-Net 候选模型")
    try:
        shutil.copy(candidate_path, UNET_DEPLOYED_WEIGHT)
        UNetInferenceEngine().reload_model()
        log = AuditLog(
            operator_id=current_user.id,
            action="unet_model_deploy",
            remarks=f"U-Net 模型已部署上线 (来源: {os.path.basename(candidate_path)})"
        )
        db.add(log)
        db.commit()
        UNET_STATUS["candidate_path"] = ""
        return {"msg": "U-Net 模型已部署上线"}
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=500, detail=f"U-Net 部署失败: {str(e)}")


@router.get("/status")
async def get_training_status():
    # 去目录里找，看有没有生成过结果图
    has_result = False
    final_metrics = None
    if os.path.exists(RUNS_DIR):
        subdirs = sorted(glob.glob(os.path.join(RUNS_DIR, "defect_seg*")), key=os.path.getmtime, reverse=True)
        if subdirs:
            latest_run = subdirs[0]
            if os.path.exists(os.path.join(latest_run, "results.png")):
                has_result = True
            # 训练结束后解析最终指标
            if not TRAINING_STATUS["is_training"]:
                results_csv = os.path.join(latest_run, "results.csv")
                if os.path.exists(results_csv):
                    try:
                        with open(results_csv, 'r') as f:
                            reader = csv.DictReader(f)
                            rows = list(reader)
                        if rows:
                            last = {k.strip(): v.strip() for k, v in rows[-1].items()}
                            best_map50 = 0.0
                            best_epoch = 0
                            for i, row in enumerate(rows):
                                cleaned = {k.strip(): v.strip() for k, v in row.items()}
                                for k, v in cleaned.items():
                                    if "map50" in k.lower() and "map50-95" not in k.lower():
                                        try:
                                            val = float(v)
                                            if val > best_map50:
                                                best_map50 = val
                                                best_epoch = i
                                        except ValueError:
                                            pass
                            final_metrics = {
                                "total_epochs": len(rows),
                                "best_epoch": best_epoch,
                                "best_mAP50": round(best_map50, 4),
                            }
                            for k, v in last.items():
                                if "loss" in k.lower() or "map" in k.lower():
                                    try:
                                        final_metrics[k] = float(v)
                                    except ValueError:
                                        pass
                    except Exception as e:
                        import logging
                        logging.getLogger("app").warning(f"Failed to parse results.csv: {e}")

    # 检查候选权重是否仍然存在
    candidate_path = TRAINING_STATUS.get("candidate_path", "")
    has_candidate = bool(candidate_path and os.path.exists(candidate_path))

    return {
        "status": TRAINING_STATUS["is_training"],
        "progress": TRAINING_STATUS["progress"],
        "has_result": has_result,
        "final_metrics": final_metrics,
        "has_candidate": has_candidate
    }


@router.get("/logs")
async def get_training_logs():
    """获取训练实时日志"""
    with TRAIN_LOG_LOCK:
        return {"logs": list(TRAIN_LOGS)}


@router.get("/result-image")
async def get_latest_result_image():
    """
    YOLO训练完成后，会自动生成直观的results.png (包含loss和mAP曲线)。
    抓取最新一次训练目录下的这张图片推给前端
    """
    if not os.path.exists(RUNS_DIR):
        raise HTTPException(status_code=404, detail="尚无训练记录")

    # 查找最新的defect_seg文件夹
    subdirs = sorted(glob.glob(os.path.join(RUNS_DIR, "defect_seg*")), key=os.path.getmtime, reverse=True)
    if not subdirs:
        raise HTTPException(status_code=404, detail="尚无训练记录")

    latest_run = subdirs[0]
    result_img_path = os.path.join(latest_run, "results.png")

    if not os.path.exists(result_img_path):
        raise HTTPException(status_code=404, detail="本轮训练尚未生成结果图表")

    return FileResponse(result_img_path)


@router.get("/metrics")
async def get_training_metrics():
    """获取训练时的硬件状态与训练指标"""
    import psutil
    import torch

    # CPU & 内存
    cpu_percent = psutil.cpu_percent(interval=0.5)
    mem = psutil.virtual_memory()
    mem_used_gb = round(mem.used / (1024**3), 1)
    mem_total_gb = round(mem.total / (1024**3), 1)
    mem_percent = mem.percent

    # GPU
    gpu_info = []
    if torch.cuda.is_available():
        for i in range(torch.cuda.device_count()):
            gpu_mem_total = torch.cuda.get_device_properties(i).total_memory / (1024**3)
            gpu_mem_used = torch.cuda.memory_allocated(i) / (1024**3)
            gpu_mem_reserved = torch.cuda.memory_reserved(i) / (1024**3)
            gpu_name = torch.cuda.get_device_name(i)
            gpu_info.append({
                "id": i,
                "name": gpu_name,
                "mem_total": round(gpu_mem_total, 1),
                "mem_used": round(gpu_mem_used, 1),
                "mem_reserved": round(gpu_mem_reserved, 1),
                "mem_percent": round(gpu_mem_used / gpu_mem_total * 100, 1) if gpu_mem_total > 0 else 0
            })

    # 训练指标（从YOLO results.csv读取）
    training_metrics = {"epochs": [], "current_epoch": 0, "total_epochs": settings.TRAIN_EPOCHS}
    if os.path.exists(RUNS_DIR):
        subdirs = sorted(glob.glob(os.path.join(RUNS_DIR, "defect_seg*")), key=os.path.getmtime, reverse=True)
        if subdirs:
            latest_run = subdirs[0]
            results_csv = os.path.join(latest_run, "results.csv")
            if os.path.exists(results_csv):
                with open(results_csv, 'r') as f:
                    reader = csv.DictReader(f)
                    for row in reader:
                        # 清理字段名空格
                        cleaned = {k.strip(): v.strip() for k, v in row.items()}
                        epoch_data = {}
                        if "epoch" in cleaned:
                            epoch_data["epoch"] = int(cleaned["epoch"])
                        # YOLO11 列名格式: train/box_loss, train/cls_loss, val/mAP50 等
                        for key in cleaned:
                            if "loss" in key.lower() or "map" in key.lower():
                                try:
                                    epoch_data[key] = float(cleaned[key])
                                except ValueError:
                                    pass
                        if epoch_data:
                            training_metrics["epochs"].append(epoch_data)
                    if training_metrics["epochs"]:
                        training_metrics["current_epoch"] = len(training_metrics["epochs"])

    return {
        "cpu_percent": cpu_percent,
        "mem_used_gb": mem_used_gb,
        "mem_total_gb": mem_total_gb,
        "mem_percent": mem_percent,
        "gpu": gpu_info,
        "training": training_metrics,
        "is_training": TRAINING_STATUS["is_training"],
        "progress": TRAINING_STATUS["progress"]
    }


@router.post("/rollback")
async def rollback_model(current_user: User = Depends(get_current_user)):
    """一键回退：删除物理挂载的微调权重，强制 L2 引擎回归基础模型"""
    target_weight_path = settings.DEPLOYED_WEIGHT
    
    if os.path.exists(target_weight_path):
        os.remove(target_weight_path)
        engine = YoloSahiEngine()
        engine.reload_model()
        return {"msg": "权重已移除，L2 引擎已回退至基础模型状态"}
    else:
        return {"msg": "当前已是基础模型，无需回退"}


@router.get("/test-infer/{image_id}")
async def test_inference(
    image_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(_require_auditor)
):
    """用候选模型对指定图像做推理测试"""
    candidate_path = TRAINING_STATUS.get("candidate_path", "")
    if not candidate_path or not os.path.exists(candidate_path):
        raise HTTPException(status_code=400, detail="没有可用的候选模型，请先完成训练")

    image = db.execute(select(ImageRecord).where(ImageRecord.id == image_id)).scalar_one_or_none()
    if not image or not os.path.exists(image.file_path):
        raise HTTPException(status_code=404, detail="图像不存在")

    try:
        model = YOLO(candidate_path)
        results = model.predict(
            source=image.file_path,
            retina_masks=True,
            conf=settings.TRAIN_CONF,
            verbose=False
        )

        detections = []
        if results and results[0].masks is not None:
            for i, mask in enumerate(results[0].masks.xy):
                points = [[float(p[0]), float(p[1])] for p in mask]
                cls_id = int(results[0].boxes.cls[i]) if results[0].boxes is not None else 0
                conf = float(results[0].boxes.conf[i]) if results[0].boxes is not None else 0.0
                label = "pore" if cls_id == 0 else "crack"
                detections.append({
                    "label": label,
                    "confidence": round(conf, 3),
                    "points": points
                })

        del model
        import torch
        if torch.cuda.is_available():
            torch.cuda.empty_cache()

        return {"detections": detections, "count": len(detections)}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"推理失败: {str(e)}")


@router.post("/deploy")
async def deploy_candidate(
    db: Session = Depends(get_db),
    current_user: User = Depends(_require_auditor)
):
    """部署候选模型为生产模型"""
    candidate_path = TRAINING_STATUS.get("candidate_path", "")
    if not candidate_path or not os.path.exists(candidate_path):
        raise HTTPException(status_code=400, detail="没有可用的候选模型")

    target_weight_path = settings.DEPLOYED_WEIGHT

    try:
        shutil.copy(candidate_path, target_weight_path)
        engine = YoloSahiEngine()
        engine.reload_model()

        log = AuditLog(
            operator_id=current_user.id,
            action="model_deploy",
            remarks=f"新模型已部署上线 (来源: {os.path.basename(candidate_path)})"
        )
        db.add(log)
        db.commit()

        TRAINING_STATUS["candidate_path"] = ""
        return {"msg": "新模型已部署上线，L2 引擎已热重载"}
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=500, detail=f"部署失败: {str(e)}")


@router.post("/discard")
async def discard_candidate(
    db: Session = Depends(get_db),
    current_user: User = Depends(_require_auditor)
):
    """丢弃候选模型，保留当前生产模型不变"""
    candidate_path = TRAINING_STATUS.get("candidate_path", "")
    if not candidate_path:
        raise HTTPException(status_code=400, detail="没有待处理的候选模型")

    if os.path.exists(candidate_path):
        os.remove(candidate_path)

    log = AuditLog(
        operator_id=current_user.id,
        action="model_discard",
        remarks=f"候选模型已丢弃，保留当前生产模型 (来源: {os.path.basename(candidate_path)})"
    )
    db.add(log)
    db.commit()

    TRAINING_STATUS["candidate_path"] = ""
    return {"msg": "候选模型已丢弃，当前生产模型保持不变"}