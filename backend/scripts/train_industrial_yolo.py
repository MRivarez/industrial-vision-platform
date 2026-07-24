import os
from ultralytics import YOLO


def train_model():
    # 动态获取刚才生成的dataset.yaml路径
    yaml_path = os.path.join(os.path.dirname(os.path.dirname(__file__)), "data_storage", "yolo_dataset", "dataset.yaml")

    # 加载Ultralytics官方的轻量级实例分割模型作为预训练基座
    print("📥 正在加载基础模型权重...")
    models_dir = os.path.join(os.path.dirname(os.path.dirname(__file__)), "models")
    model = YOLO(os.path.join(models_dir, "yolov8n-seg.pt"))

    print(f"🔥 启动工业领域适应性微调 (Fine-tuning)...")
    # 核心训练参数设计 (针对4060 8GB显存优化)
    results = model.train(
        data=yaml_path,
        epochs=50,  # 50轮
        imgsz=1024,  # 4096原图直接缩放会导致特征丢失
        batch=2,  # 压低Batch Size防止OOM
        device=0,  # 强制使用第一块GPU
        project="industrial_runs",
        name="defect_seg_v1",  # 训练日志与权重的保存目录
        patience=20,  # 早停机制，防止过拟合
        workers=2  # 防止进程死锁
    )

    print("\n✅ 炼丹完成！最佳权重已保存。")


if __name__ == "__main__":
    train_model()