import os
import shutil
import tempfile
from fastapi import APIRouter, Depends, HTTPException, UploadFile, File
from sqlalchemy.orm import Session
from sqlalchemy import select
from starlette.concurrency import run_in_threadpool

from app.db.database import get_db, DATA_DIR
from app.db.models import User, ImageRecord, ImageStatus, AuditLog
from datetime import datetime
from app.api.v1_auth import get_current_user
from app.api.schemas import PointPrompt, SubspaceADRequest, SubspaceADSaveRequest
from app.engine.subspace_ad import SubspaceADEngine
from app.engine.subspace_result_io import save_subspace_result_images
from app.engine.image_io import ImageFileError, validate_image_file
from app.engine.unet_inference import UNetInferenceEngine

# 延迟导入，防止在路由加载时立刻占用显存
from app.engine.yolo_sahi import YoloSahiEngine
from app.engine.sam_interactive import SamInteractiveEngine


router = APIRouter()


@router.post("/yolo-sahi/{image_id}")
async def trigger_auto_annotation(
        image_id: int,
        db: Session = Depends(get_db),
        current_user: User = Depends(get_current_user)
):
    # 1. 校验资产状态
    image = db.execute(select(ImageRecord).where(ImageRecord.id == image_id)).scalar_one_or_none()
    if not image:
        raise HTTPException(status_code=404, detail="图像资产不存在")
    if not os.path.exists(image.file_path):
        raise HTTPException(status_code=404, detail="物理文件已丢失")

    # 2. 线程池隔离执行大图切片推理
    yolo_engine = YoloSahiEngine()
    try:
        annotations = await run_in_threadpool(yolo_engine.predict_4k_image, image.file_path)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"L2 引擎推理崩溃: {str(e)}")

    # 3. 状态机推进与日志记录
    old_status = image.status
    image.status = ImageStatus.AUTO_ANNOTATED

    audit_log = AuditLog(
        image_id=image.id,
        operator_id=current_user.id,
        action="ai_auto_annotate",
        previous_status=old_status,
        new_status=ImageStatus.AUTO_ANNOTATED,
        remarks=f"YOLO+SAHI 共检出 {len(annotations)} 个疑似缺陷"
    )

    db.add(audit_log)
    db.commit()

    return {"msg": "智能预标注完成", "annotations": annotations}


@router.post("/sam-point/{image_id}")
async def trigger_interactive_segmentation(
        image_id: int,
        prompt: PointPrompt,  # 稍后补充
        db: Session = Depends(get_db),
        current_user: User = Depends(get_current_user)
):
    image = db.execute(select(ImageRecord).where(ImageRecord.id == image_id)).scalar_one_or_none()
    if not image:
        raise HTTPException(status_code=404, detail="图像不存在")

    sam_engine = SamInteractiveEngine()
    try:
        result = await run_in_threadpool(sam_engine.predict_by_point, image.file_path, prompt.x, prompt.y)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"SAM 引擎抠图失败: {str(e)}")

    # 交互式标注仅返回多边形，不改变核心状态机，交由前端用户确认后再通过独立接口保存
    return {"msg": "边缘提取成功", "data": result}


@router.post("/subspace-ad-upload/{image_id}")
async def trigger_subspace_anomaly_detection_upload(
    image_id: int,
    ref_image: UploadFile = File(...), # 接收前端传来的物理文件流
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """接收本地上传的基准图，进行双通道DINOv2流形残差投影（文件上传模式，向后兼容）"""
    target_image = db.execute(select(ImageRecord).where(ImageRecord.id == image_id)).scalar_one_or_none()
    if not target_image or not os.path.exists(target_image.file_path):
        raise HTTPException(status_code=404, detail="目标盲测图像不存在或文件丢失")
    try:
        validate_image_file(target_image.file_path)
    except ImageFileError as e:
        raise HTTPException(status_code=400, detail=f"目标图像{str(e)}")

    # 利用tempfile创建一个阅后即焚的临时文件，用于存放基准图
    with tempfile.NamedTemporaryFile(delete=False, suffix=".png") as tmp:
        shutil.copyfileobj(ref_image.file, tmp)
        tmp_ref_path = tmp.name

    try:
        validate_image_file(tmp_ref_path)
    except ImageFileError as e:
        if os.path.exists(tmp_ref_path):
            os.remove(tmp_ref_path)
        raise HTTPException(status_code=400, detail=f"参考图像{str(e)}")

    subspace_engine = SubspaceADEngine()
    try:
        # 将目标图（硬盘）与基准图（临时目录）送入引擎
        result = await run_in_threadpool(
            subspace_engine.generate_anomaly_heatmap,
            target_image.file_path,
            tmp_ref_path
        )
        return {"msg": "异常热力图生成成功", "data": result}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"L3 引擎推理崩溃: {str(e)}")
    finally:
        # 无论张量计算成功还是崩溃报错，务必清理掉临时基准图，防止塞满服务器硬盘
        if os.path.exists(tmp_ref_path):
            os.remove(tmp_ref_path)


@router.get("/subspace-ad/references")
async def list_subspace_ad_references(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """返回所有已封存(TRAINING_READY)和良品(GOOD_SAMPLE)的图像资产，供选择参考图"""
    records = db.execute(
        select(ImageRecord)
        .where(ImageRecord.status.in_([ImageStatus.TRAINING_READY, ImageStatus.GOOD_SAMPLE]))
        .order_by(ImageRecord.created_at.desc())
    ).scalars().all()
    return {
        "data": [
            {
                "id": r.id,
                "batch_number": r.batch_number,
                "display_name": r.display_name or r.batch_number,
                "part_model": r.part_model,
                "created_at": r.created_at.strftime("%Y-%m-%d %H:%M"),
            }
            for r in records
        ]
    }


@router.post("/subspace-ad/{image_id}")
async def run_subspace_ad_inference(
    image_id: int,
    req: SubspaceADRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """从数据库选择参考图进行异常检测，支持持久化结果"""
    # 校验目标图
    target_image = db.execute(select(ImageRecord).where(ImageRecord.id == image_id)).scalar_one_or_none()
    if not target_image or not os.path.exists(target_image.file_path):
        raise HTTPException(status_code=404, detail="目标图像不存在或文件丢失")

    try:
        validate_image_file(target_image.file_path)
    except ImageFileError as e:
        raise HTTPException(status_code=400, detail=f"目标图像{str(e)}")

    # 校验多张参考图
    ref_paths = []
    for ref_id in req.ref_image_ids:
        if ref_id == image_id:
            raise HTTPException(status_code=400, detail="参考图与目标图不能是同一张")
        ref_image = db.execute(select(ImageRecord).where(ImageRecord.id == ref_id)).scalar_one_or_none()
        if not ref_image or not os.path.exists(ref_image.file_path):
            raise HTTPException(status_code=404, detail=f"参考图 #{ref_id} 不存在或文件丢失")
        if ref_image.status not in (ImageStatus.TRAINING_READY, ImageStatus.GOOD_SAMPLE):
            raise HTTPException(status_code=400, detail=f"参考图 #{ref_id} 必须是已封存(TRAINING_READY)或良品(GOOD_SAMPLE)状态的资产")
        try:
            validate_image_file(ref_image.file_path)
        except ImageFileError as e:
            raise HTTPException(status_code=400, detail=f"参考图 #{ref_id} {str(e)}")
        ref_paths.append(ref_image.file_path)

    subspace_engine = SubspaceADEngine()
    try:
        result = await run_in_threadpool(
            subspace_engine.generate_anomaly_heatmap,
            target_image.file_path,
            ref_paths,
            req.threshold
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"L3 引擎推理崩溃: {str(e)}")

    # 持久化结果
    if req.save_result:
        saved_paths = save_subspace_result_images(
            image_id=image_id,
            target_image_path=target_image.file_path,
            heatmap_base64=result["heatmap_base64"],
            defect_contours=result["defect_contours"],
            output_root=DATA_DIR,
        )

        old_status = target_image.status
        target_image.heatmap_path = saved_paths["heatmap_path"]
        target_image.ai_confidence = result["anomaly_score"]

        audit_log = AuditLog(
            image_id=image_id,
            operator_id=current_user.id,
            action="subspace_ad_infer",
            previous_status=old_status,
            new_status=old_status,
            remarks=f"异常检测完成，参考图 {len(ref_paths)} 张，评分={result['anomaly_score']:.4f}，检出 {len(result['defect_contours'])} 个异常区域，结果图={saved_paths['result_image_path']}，展示图={saved_paths['figure_path']}"
        )
        db.add(audit_log)
        db.commit()

    # 返回时移除原始 PNG 字节（前端只需要 base64）
    result.pop("heatmap_png_bytes", None)
    return {"msg": "异常检测完成", "data": result}


@router.post("/subspace-ad/{image_id}/save-result")
async def save_subspace_ad_result(
    image_id: int,
    req: SubspaceADSaveRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """保存当前流形残差热力图和标定结果图，不重复执行推理"""
    target_image = db.execute(select(ImageRecord).where(ImageRecord.id == image_id)).scalar_one_or_none()
    if not target_image or not os.path.exists(target_image.file_path):
        raise HTTPException(status_code=404, detail="目标图像不存在或文件丢失")

    try:
        saved_paths = save_subspace_result_images(
            image_id=image_id,
            target_image_path=target_image.file_path,
            heatmap_base64=req.heatmap_base64,
            defect_contours=[contour.model_dump() for contour in req.defect_contours],
            output_root=DATA_DIR,
        )
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"结果保存失败: {str(e)}")

    old_status = target_image.status
    target_image.heatmap_path = saved_paths["heatmap_path"]
    target_image.ai_confidence = req.anomaly_score

    audit_log = AuditLog(
        image_id=image_id,
        operator_id=current_user.id,
        action="subspace_ad_save_result",
        previous_status=old_status,
        new_status=old_status,
        remarks=f"保存流形残差结果图，评分={req.anomaly_score:.4f}，检出 {len(req.defect_contours)} 个异常区域，结果图={saved_paths['result_image_path']}，展示图={saved_paths['figure_path']}"
    )
    db.add(audit_log)
    db.commit()

    return {"msg": "流形残差结果已保存", "data": saved_paths}


@router.get("/subspace-ad/heatmap/{image_id}")
async def get_persisted_heatmap(
    image_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """返回已持久化的热力图 PNG 文件"""
    image = db.execute(select(ImageRecord).where(ImageRecord.id == image_id)).scalar_one_or_none()
    if not image or not image.heatmap_path or not os.path.exists(image.heatmap_path):
        raise HTTPException(status_code=404, detail="热力图不存在")
    from fastapi.responses import FileResponse
    return FileResponse(image.heatmap_path, media_type="image/png")

@router.post("/unet/{image_id}")
async def trigger_unet_detection(
    image_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """使用已训练 U-Net 对单张图像生成语义分割预标注。"""
    image = db.execute(select(ImageRecord).where(ImageRecord.id == image_id)).scalar_one_or_none()
    if not image or not os.path.exists(image.file_path):
        raise HTTPException(status_code=404, detail="图像资产丢失")

    engine = UNetInferenceEngine()
    try:
        detections = await run_in_threadpool(engine.predict, image.file_path)
        return {"msg": "U-Net 预标注完成", "data": detections}
    except FileNotFoundError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"U-Net 推理引擎崩溃: {str(e)}")


@router.post("/yolo/{image_id}")
async def trigger_yolo_detection(
    image_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """一键全自动全图切片扫描"""
    image = db.execute(select(ImageRecord).where(ImageRecord.id == image_id)).scalar_one_or_none()
    if not image or not os.path.exists(image.file_path):
        raise HTTPException(status_code=404, detail="图像资产丢失")

    engine = YoloSahiEngine()
    try:
        # 将耗时的SAHI扫描抛入线程池
        detections = await run_in_threadpool(engine.predict, image.file_path)
        return {"msg": "雷达扫描完成", "data": detections}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"推理引擎崩溃: {str(e)}")
