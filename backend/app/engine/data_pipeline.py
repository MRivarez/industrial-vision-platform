import os
import json
import shutil
import cv2
import numpy as np
import albumentations as A
import concurrent.futures
from sqlalchemy import select
from app.db.database import SessionLocal, DATA_DIR
from app.db.models import ImageRecord, ImageStatus, AuditLog
from app.core.config import settings
from app.engine.mask_utils import annotation_to_yolo_polygons

def safe_rmtree(path, retries=3, delay=0.5):
    """安全删除目录，处理 Windows 下的文件锁定和只读属性"""
    import time
    import stat

    def on_error(func, path, exc_info):
        try:
            os.chmod(path, stat.S_IWRITE)
            func(path)
        except Exception:
            pass

    for i in range(retries):
        try:
            if os.path.exists(path):
                shutil.rmtree(path, onerror=on_error)
            return True
        except Exception:
            if i < retries - 1:
                time.sleep(delay)
            else:
                print(f"Warning: Failed to delete {path} after {retries} retries.")
                return False

# 锁定导出路径
EXPORT_DIR = os.path.join(DATA_DIR, "yolo_dataset")
TRAIN_IMAGES_DIR = os.path.join(EXPORT_DIR, "images", "train")
TRAIN_LABELS_DIR = os.path.join(EXPORT_DIR, "labels", "train")
VAL_IMAGES_DIR = os.path.join(EXPORT_DIR, "images", "val")
VAL_LABELS_DIR = os.path.join(EXPORT_DIR, "labels", "val")
TEST_IMAGES_DIR = os.path.join(EXPORT_DIR, "images", "test")
TEST_LABELS_DIR = os.path.join(EXPORT_DIR, "labels", "test")
SPLIT_MANIFEST_PATH = os.path.join(EXPORT_DIR, "split_manifest.json")
UNET_EXPORT_DIR = os.path.join(DATA_DIR, "unet_dataset")

# 向后兼容：增强管线写入 train 目录
IMAGES_DIR = TRAIN_IMAGES_DIR
LABELS_DIR = TRAIN_LABELS_DIR

# 类别映射
CLASS_MAPPING = settings.CLASS_MAPPING

# 增强目标尺寸
OPTIMAL_SIZE = settings.AUGMENT_OPTIMAL_SIZE


def normalize_polygon(points, width, height):
    normalized = []
    for p in points:
        nx = max(0.0, min(1.0, p[0] / width))
        ny = max(0.0, min(1.0, p[1] / height))
        normalized.extend([f"{nx:.6f}", f"{ny:.6f}"])
    return " ".join(normalized)


def build_transform_pipeline(is_v2: bool):
    """构建增强管线，多进程中每个子进程独立调用以避免pickle问题"""
    geo_ops = []
    if is_v2:
        geo_ops = [
            A.Affine(rotate=settings.AUGMENT_ROTATE, shear=settings.AUGMENT_SHEAR, p=0.5),
            A.ElasticTransform(alpha=1, sigma=settings.AUGMENT_SIGMA, p=0.5),
            A.GridDistortion(p=0.5),
            A.Perspective(scale=settings.AUGMENT_SCALE, p=0.5),
        ]
        noise_op = A.GaussNoise(std_range=(0.01, 0.04), p=0.5)
    else:
        geo_ops = [
            A.ElasticTransform(alpha=1, sigma=50, alpha_affine=50, p=0.5),
            A.GridDistortion(p=0.5),
            A.Perspective(scale=(0.05, 0.1), p=0.5),
        ]
        noise_op = A.GaussNoise(var_limit=(10.0, 60.0), p=0.5)

    return A.Compose([
        A.HorizontalFlip(p=0.5),
        A.VerticalFlip(p=0.5),
        A.RandomRotate90(p=0.5),
        A.OneOf(geo_ops, p=0.8),
        A.OneOf([
            A.CLAHE(clip_limit=4.0, p=0.5),
            A.Sharpen(p=0.5),
            A.RandomGamma(gamma_limit=(80, 120), p=0.5),
        ], p=0.8),
        noise_op,
    ], keypoint_params=A.KeypointParams(format='xy', remove_invisible=False))


def export_base_dataset(selected_ids=None):
    """阶段一：从数据库提取TRAINING_READY资产，导出为YOLO标准格式（含 train/val 划分）"""
    import random
    db = SessionLocal()

    safe_rmtree(EXPORT_DIR)
    os.makedirs(TRAIN_IMAGES_DIR, exist_ok=True)
    os.makedirs(TRAIN_LABELS_DIR, exist_ok=True)
    os.makedirs(VAL_IMAGES_DIR, exist_ok=True)
    os.makedirs(VAL_LABELS_DIR, exist_ok=True)

    query = select(ImageRecord).where(ImageRecord.status == ImageStatus.TRAINING_READY)
    if selected_ids:
        query = query.where(ImageRecord.id.in_(selected_ids))
    records = db.execute(query).scalars().all()

    if not records:
        db.close()
        raise ValueError("没有选中的或符合条件的 TRAINING_READY (已审计) 状态数据！")

    # 随机打散后按比例切分
    records = list(records)
    random.shuffle(records)
    val_count = max(1, int(len(records) * settings.VAL_SPLIT_RATIO))
    val_set = set(r.id for r in records[:val_count])

    train_count = 0
    val_count_actual = 0
    for record in records:
        if not os.path.exists(record.file_path) or not os.path.exists(record.mask_path):
            continue

        # 根据是否在验证集决定目标目录
        if record.id in val_set:
            img_dir, lbl_dir = VAL_IMAGES_DIR, VAL_LABELS_DIR
        else:
            img_dir, lbl_dir = TRAIN_IMAGES_DIR, TRAIN_LABELS_DIR

        ext = record.file_path.split('.')[-1]
        base_name = f"ct_base_{record.id}"
        img_path = os.path.join(img_dir, f"{base_name}.{ext}")
        shutil.copy(record.file_path, img_path)

        img_data = np.fromfile(img_path, dtype=np.uint8)
        img = cv2.imdecode(img_data, cv2.IMREAD_UNCHANGED)
        if img is None:
            continue
        height, width = img.shape[:2]

        with open(record.mask_path, 'r', encoding='utf-8') as f:
            mask_data = json.load(f)

        txt_path = os.path.join(lbl_dir, f"{base_name}.txt")
        with open(txt_path, 'w', encoding='utf-8') as f_txt:
            for poly in mask_data:
                class_id = CLASS_MAPPING.get(poly.get('label', 'pore'), 0)
                for polygon_points in annotation_to_yolo_polygons(poly, width, height):
                    norm_str = normalize_polygon(polygon_points, width, height)
                    f_txt.write(f"{class_id} {norm_str}\n")

        if record.id in val_set:
            val_count_actual += 1
        else:
            train_count += 1

    # 生成类别名称字符串
    class_names = "\n".join(f"  {v}: {k}" for k, v in sorted(CLASS_MAPPING.items(), key=lambda x: x[1]))
    yaml_path = os.path.join(EXPORT_DIR, "dataset.yaml")
    with open(yaml_path, 'w', encoding='utf-8') as f_yaml:
        f_yaml.write(f"path: {EXPORT_DIR}\n")
        f_yaml.write("train: images/train\n")
        f_yaml.write("val: images/val\n")
        f_yaml.write(f"names:\n{class_names}\n")

    db.close()
    print(f"[数据集] 导出完成: 训练集 {train_count} 张, 验证集 {val_count_actual} 张")
    return train_count + val_count_actual


AUGMENT_STATE = {
    "is_running": False,
    "progress": 0,
    "total": 0,
    "current": 0,
    "current_file": "",
    "cancel": False,
    "log": [],
    "aug_batch_id": ""
}


def process_single_augmentation(task_id, image, bboxes, is_v2, orig_w, orig_h, labels_dir, images_dir, base_id, ext):
    """单次增强的独立原子任务，多核CPU并发调用

    注意：transform在子进程中重建，避免pickle序列化问题
    """
    try:
        # 子进程内部重建transform管线
        transform = build_transform_pipeline(is_v2)

        # 提取所有关键点
        all_keypoints = []
        keypoint_idx_map = []
        for poly_idx, bbox in enumerate(bboxes):
            for pt in bbox["points"]:
                all_keypoints.append(pt)
                keypoint_idx_map.append(poly_idx)

        # 核心：执行矩阵增强（图像和关键点同步形变）
        transformed = transform(image=image, keypoints=all_keypoints)
        t_image = transformed['image']
        t_keypoints = transformed['keypoints']

        # 健壮性检查：关键点数量可能因变换而减少
        if len(t_keypoints) != len(all_keypoints):
            # 尝试按位置匹配可见点
            t_keypoints = list(t_keypoints)

        # 重组多边形
        t_bboxes = {idx: [] for idx in range(len(bboxes))}
        for pt, poly_idx in zip(t_keypoints, keypoint_idx_map):
            t_bboxes[poly_idx].append(pt)

        # 保存新图像（使用imencode + tofile兼容Unicode路径）
        aug_name = f"{base_id}_aug_{task_id}"
        out_img_path = os.path.join(images_dir, f"{aug_name}.{ext}")
        res, buffer = cv2.imencode(f".{ext}", t_image)
        if res:
            buffer.tofile(out_img_path)

        # 保存新标签（重新归一化，使用变换后图像的宽高）
        t_h, t_w = t_image.shape[:2]
        with open(os.path.join(labels_dir, f"{aug_name}.txt"), 'w') as f_out:
            for poly_idx, pts in t_bboxes.items():
                if not pts:
                    continue
                c_id = bboxes[poly_idx]["class"]
                norm_str = normalize_polygon(pts, t_w, t_h)
                f_out.write(f"{c_id} {norm_str}\n")

        return {"success": True, "task_id": task_id, "base_id": base_id}
    except Exception as e:
        print(f"[Worker] 增强子任务失败 {base_id}_aug_{task_id}: {str(e)}")
        return {"success": False, "task_id": task_id, "base_id": base_id, "error": str(e)}


def run_augmentation_pipeline(multiply_factor=None, selected_ids=None):
    if multiply_factor is None:
        multiply_factor = settings.AUGMENT_MULTIPLY_FACTOR
    """阶段二：使用Albumentations进行物理增强与坐标同步形变（多进程并行）"""
    base_count = export_base_dataset(selected_ids=selected_ids)

    # 检测Albumentations版本，适配API差异
    alb_version = getattr(A, "__version__", "1.0.0")
    is_v2 = int(alb_version.split('.')[0]) >= 2

    images = [f for f in os.listdir(IMAGES_DIR) if f.startswith("ct_base_")]
    if not images:
        AUGMENT_STATE["is_running"] = False
        AUGMENT_STATE["log"].append("没有找到基准图像，增强任务终止")
        return base_count, 0

    # 计算总任务数用于进度追踪
    total_tasks = len(images) * multiply_factor
    from datetime import datetime
    aug_batch_id = datetime.now().strftime("%Y%m%d%H%M%S")
    AUGMENT_STATE["total"] = total_tasks
    AUGMENT_STATE["current"] = 0
    AUGMENT_STATE["is_running"] = True
    AUGMENT_STATE["cancel"] = False
    AUGMENT_STATE["progress"] = 0
    AUGMENT_STATE["log"] = []
    AUGMENT_STATE["aug_batch_id"] = aug_batch_id

    log_msg = f"开始增强: {len(images)} 张基准图, 每张生成 {multiply_factor} 倍, 共 {total_tasks} 个任务"
    AUGMENT_STATE["log"].append(log_msg)
    print(f"[Augment] {log_msg}")

    # 设置进程数（保留1个核心给系统）
    max_workers = max(1, os.cpu_count() - 1)
    AUGMENT_STATE["log"].append(f"启用 {max_workers} 个进程并行处理")

    aug_count = 0
    futures = []

    # 预先加载所有图像和标注数据（避免在子进程中重复IO）
    image_data_cache = {}
    for img_name in images:
        base_id = img_name.split('.')[0]
        ext = img_name.split('.')[-1]
        img_path = os.path.join(IMAGES_DIR, img_name)
        txt_path = os.path.join(LABELS_DIR, f"{base_id}.txt")

        if not os.path.exists(txt_path):
            continue

        # 读取图像
        img_data = np.fromfile(img_path, dtype=np.uint8)
        image = cv2.imdecode(img_data, cv2.IMREAD_COLOR)
        if image is None:
            continue

        orig_h, orig_w = image.shape[:2]

        # 解析YOLO txt标注，转换为keypoints格式
        bboxes = []
        with open(txt_path, 'r') as f:
            for line in f:
                parts = line.strip().split()
                if len(parts) < 3:
                    continue
                c_id = parts[0]
                pts = []
                for i in range(1, len(parts), 2):
                    x = max(0.0, min(float(parts[i]) * orig_w, orig_w - 1.0))
                    y = max(0.0, min(float(parts[i + 1]) * orig_h, orig_h - 1.0))
                    pts.append((x, y))
                bboxes.append({"class": c_id, "points": pts})

        if not bboxes:
            continue

        image_data_cache[base_id] = {
            "image": image,
            "bboxes": bboxes,
            "ext": ext,
            "orig_w": orig_w,
            "orig_h": orig_h
        }

    # 使用ProcessPoolExecutor并行执行增强任务
    try:
        with concurrent.futures.ProcessPoolExecutor(max_workers=max_workers) as executor:
            # 批量提交所有任务
            for base_id, data in image_data_cache.items():
                for i in range(multiply_factor):
                    # 检查取消信号（在提交任务前检查）
                    if AUGMENT_STATE["cancel"]:
                        break

                    future = executor.submit(
                        process_single_augmentation,
                        i,
                        data["image"],
                        data["bboxes"],
                        is_v2,
                        data["orig_w"],
                        data["orig_h"],
                        LABELS_DIR,
                        IMAGES_DIR,
                        base_id,
                        data["ext"]
                    )
                    futures.append(future)

                if AUGMENT_STATE["cancel"]:
                    break

            # 主进程：收集结果并更新进度
            completed = 0
            for future in concurrent.futures.as_completed(futures):
                # 检查取消信号
                if AUGMENT_STATE["cancel"]:
                    executor.shutdown(wait=False, cancel_futures=True)
                    msg = f"增强任务已取消，已完成 {aug_count}/{total_tasks}"
                    AUGMENT_STATE["log"].append(msg)
                    print(f"[Augment] {msg}")
                    break

                result = future.result()
                completed += 1

                # 更新进度状态
                AUGMENT_STATE["current"] = completed
                AUGMENT_STATE["progress"] = int((completed / len(futures)) * 100) if futures else 0
                if result["success"]:
                    aug_count += 1
                    AUGMENT_STATE["current_file"] = f"{result['base_id']}_aug_{result['task_id']}"
                else:
                    AUGMENT_STATE["log"].append(f"任务失败: {result.get('error', 'unknown')}")

    except Exception as e:
        import traceback
        traceback.print_exc()
        AUGMENT_STATE["log"].append(f"多进程池异常: {str(e)}")

    # 最终状态更新
    AUGMENT_STATE["is_running"] = False
    AUGMENT_STATE["progress"] = 100
    final_msg = f"增强完成: {base_count} 基准 + {aug_count} 增强, 总计 {base_count + aug_count} 件"
    AUGMENT_STATE["log"].append(final_msg)
    print(f"[Augment] {final_msg}")

    return base_count, aug_count


def yolo_txt_to_json_mask(txt_path, img_w, img_h):
    """将YOLO txt标注转换为JSON多边形掩码格式（绝对坐标）"""
    polygons = []
    if not os.path.exists(txt_path):
        return polygons
    with open(txt_path, 'r') as f:
        for line in f:
            parts = line.strip().split()
            if len(parts) < 3:
                continue
            class_id = int(parts[0])
            label = "pore" if class_id == 0 else "crack"
            points = []
            for i in range(1, len(parts), 2):
                x = round(float(parts[i]) * img_w)
                y = round(float(parts[i + 1]) * img_h)
                points.append([x, y])
            polygons.append({"label": label, "points": points, "geometry": "polygon", "source": "augmentation"})
    return polygons


def register_augmented_assets(auditor_id, aug_batch_id=None):
    """将yolo_dataset目录下所有增强资产注册到数据库，业务员=审计员

    已存在于数据库中的图片（按file_path去重）会被跳过。
    aug_batch_id 为空时使用文件名中提取的批次标识。
    """
    db = SessionLocal()
    annotations_dir = os.path.join(DATA_DIR, "annotations")
    os.makedirs(annotations_dir, exist_ok=True)

    if not os.path.exists(IMAGES_DIR):
        db.close()
        return 0

    aug_images = sorted([f for f in os.listdir(IMAGES_DIR) if "_aug_" in f])
    registered = 0

    for img_name in aug_images:
        img_path = os.path.join(IMAGES_DIR, img_name)
        base_id = img_name.rsplit('.', 1)[0]
        txt_path = os.path.join(LABELS_DIR, f"{base_id}.txt")

        # 按文件路径去重，已注册则跳过
        existing = db.execute(
            select(ImageRecord).where(ImageRecord.file_path == img_path)
        ).scalar_one_or_none()
        if existing:
            continue

        # 读取图片尺寸
        img_data = np.fromfile(img_path, dtype=np.uint8)
        img = cv2.imdecode(img_data, cv2.IMREAD_UNCHANGED)
        if img is None:
            continue
        img_h, img_w = img.shape[:2]

        # 转换YOLO标注为JSON掩码
        mask_json = yolo_txt_to_json_mask(txt_path, img_w, img_h)

        # 保存JSON掩码文件
        mask_filename = f"mask_aug_{base_id}.json"
        mask_path = os.path.join(annotations_dir, mask_filename)
        with open(mask_path, 'w', encoding='utf-8') as f:
            json.dump(mask_json, f, ensure_ascii=False)

        # 统计缺陷
        pore_count = sum(1 for p in mask_json if p["label"] == "pore")
        crack_count = sum(1 for p in mask_json if p["label"] == "crack")

        # 生成批次号
        if aug_batch_id:
            batch_number = f"AUG-{aug_batch_id}-{registered + 1:04d}"
        else:
            # 从文件名提取原始批次ID，如 ct_base_1_aug_3 -> 1_aug_3
            batch_number = f"AUG-{base_id}"

        record = ImageRecord(
            batch_number=batch_number,
            part_model=f"增强样本 (气孔:{pore_count} 裂缝:{crack_count})",
            file_path=img_path,
            mask_path=mask_path,
            status=ImageStatus.TRAINING_READY,
            uploader_id=auditor_id
        )
        db.add(record)
        registered += 1

    if registered > 0:
        db.commit()
        msg = f"已将 {registered} 件增强资产注册到数据库"
        AUGMENT_STATE["log"].append(msg)
        print(f"[Augment] {msg}")
    db.close()
    return registered


def sync_augmented_assets(auditor_id):
    """同步：将yolo_dataset目录下所有尚未入库的增强图片注册为资产"""
    return register_augmented_assets(auditor_id)