import os
import json
import shutil
import random
import cv2
from sqlalchemy import create_engine, select
from sqlalchemy.orm import sessionmaker
import sys

# 将后端根目录加入系统路径，以便导入数据库模型
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.db.models import ImageRecord, ImageStatus
from app.db.database import SQLALCHEMY_DATABASE_URL
from app.core.config import settings

# 初始化独立数据库会话
engine = create_engine(SQLALCHEMY_DATABASE_URL)
SessionLocal = sessionmaker(bind=engine)
db = SessionLocal()

# 定义导出目录
EXPORT_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), "data_storage", "yolo_dataset")
TRAIN_IMAGES_DIR = os.path.join(EXPORT_DIR, "images", "train")
TRAIN_LABELS_DIR = os.path.join(EXPORT_DIR, "labels", "train")
VAL_IMAGES_DIR = os.path.join(EXPORT_DIR, "images", "val")
VAL_LABELS_DIR = os.path.join(EXPORT_DIR, "labels", "val")

os.makedirs(TRAIN_IMAGES_DIR, exist_ok=True)
os.makedirs(TRAIN_LABELS_DIR, exist_ok=True)
os.makedirs(VAL_IMAGES_DIR, exist_ok=True)
os.makedirs(VAL_LABELS_DIR, exist_ok=True)

CLASS_MAPPING = settings.CLASS_MAPPING


def normalize_polygon(points, width, height):
    """将绝对坐标转换为0~1的归一化一维数组"""
    normalized = []
    for p in points:
        nx = max(0.0, min(1.0, p[0] / width))
        ny = max(0.0, min(1.0, p[1] / height))
        normalized.extend([f"{nx:.6f}", f"{ny:.6f}"])
    return " ".join(normalized)


def export_dataset():
    print("🚀 启动高质量资产提取流水线...")

    records = db.execute(
        select(ImageRecord).where(ImageRecord.status == ImageStatus.TRAINING_READY)
    ).scalars().all()

    if not records:
        print("❌ 数据库中没有 TRAINING_READY 状态的资产。请先在审计大盘中通过一批数据！")
        return

    # 随机打散后按比例切分
    records = list(records)
    random.shuffle(records)
    val_count = max(1, int(len(records) * settings.VAL_SPLIT_RATIO))
    val_set = set(r.id for r in records[:val_count])

    train_count = 0
    val_count_actual = 0
    for record in records:
        if not os.path.exists(record.file_path) or not os.path.exists(record.mask_path):
            print(f"⚠️ 资产丢失跳过: ID {record.id}")
            continue

        if record.id in val_set:
            img_dir, lbl_dir = VAL_IMAGES_DIR, VAL_LABELS_DIR
        else:
            img_dir, lbl_dir = TRAIN_IMAGES_DIR, TRAIN_LABELS_DIR

        ext = record.file_path.split('.')[-1]
        new_img_name = f"ct_{record.id}.{ext}"
        new_img_path = os.path.join(img_dir, new_img_name)
        shutil.copy(record.file_path, new_img_path)

        img = cv2.imread(record.file_path, cv2.IMREAD_UNCHANGED)
        height, width = img.shape[:2]

        with open(record.mask_path, 'r', encoding='utf-8') as f:
            mask_data = json.load(f)

        txt_name = f"ct_{record.id}.txt"
        txt_path = os.path.join(lbl_dir, txt_name)

        with open(txt_path, 'w', encoding='utf-8') as f_txt:
            for poly in mask_data:
                label_str = poly.get('label', 'pore')
                class_id = CLASS_MAPPING.get(label_str, 0)
                norm_str = normalize_polygon(poly['points'], width, height)
                f_txt.write(f"{class_id} {norm_str}\n")

        if record.id in val_set:
            val_count_actual += 1
        else:
            train_count += 1

    # 生成 YOLO dataset.yaml
    class_names = "\n".join(f"  {v}: {k}" for k, v in sorted(CLASS_MAPPING.items(), key=lambda x: x[1]))
    yaml_path = os.path.join(EXPORT_DIR, "dataset.yaml")
    with open(yaml_path, 'w', encoding='utf-8') as f_yaml:
        f_yaml.write(f"path: {EXPORT_DIR}\n")
        f_yaml.write("train: images/train\n")
        f_yaml.write("val: images/val\n")
        f_yaml.write(f"names:\n{class_names}\n")

    print(f"\n🎉 割接完成！训练集 {train_count} 张, 验证集 {val_count_actual} 张。")
    print(f"📁 数据集及 YAML 配置文件已生成于: {EXPORT_DIR}")


if __name__ == "__main__":
    export_dataset()
