import os
from pydantic_settings import BaseSettings

_BACKEND_DIR = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
_MODELS_DIR = os.path.join(_BACKEND_DIR, "models")


class Settings(BaseSettings):
    PROJECT_NAME: str = "Industrial Vision Platform"
    VERSION: str = "2.0.0"
    DEBUG: bool = True

    # JWT / Auth
    SECRET_KEY: str = "09d25e094faa6ca2556c818166b7a9563b93f7099f6f0f4caa6cf63b88e8d3e7"
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60
    INIT_KEY: str = "industrial-vision-init-2026"

    # CORS
    CORS_ORIGINS: list[str] = ["*"]

    # 模型权重路径
    MODELS_DIR: str = _MODELS_DIR
    YOLO_BASE_WEIGHT: str = os.path.join(_MODELS_DIR, "yolo11s-seg.pt")
    YOLO_FALLBACK_WEIGHT: str = os.path.join(_MODELS_DIR, "yolov8n-seg.pt")
    SAM_WEIGHT: str = os.path.join(_MODELS_DIR, "mobile_sam.pt")
    DEPLOYED_WEIGHT: str = os.path.join(_MODELS_DIR, "best_industrial.pt")

    # YOLO训练参数
    TRAIN_EPOCHS: int = 100
    TRAIN_IMGSZ: int = 640
    TRAIN_BATCH: int = 8
    TRAIN_WORKERS: int = 4
    TRAIN_PATIENCE: int = 15
    TRAIN_PROJECT: str = "industrial_runs"
    TRAIN_NAME: str = "defect_seg"
    TRAIN_CONF: float = 0.25  # 测试推理置信度阈值

    # SAHI切片推理参数
    SAHI_SLICE_SIZE: int = 1024
    SAHI_OVERLAP_RATIO: float = 0.2
    SAHI_CONFIDENCE: float = 0.25

    # 数据增强参数
    AUGMENT_MULTIPLY_FACTOR: int = 20
    AUGMENT_OPTIMAL_SIZE: int = 1024
    AUGMENT_ROTATE: tuple = (-10, 10)
    AUGMENT_SHEAR: tuple = (-5, 5)
    AUGMENT_SIGMA: int = 50
    AUGMENT_SCALE: tuple = (0.05, 0.1)

    # SubspaceAD 参数
    SUBSPACE_DINOV2_MODEL: str = "dinov2_vits14"
    SUBSPACE_INPUT_SIZE: int = 518
    SUBSPACE_PCA_RATIO: float = 0.2
    SUBSPACE_ANOMALY_PERCENTILE: int = 95
    SUBSPACE_MIN_CONTOUR_AREA: int = 50
    SUBSPACE_DEFAULT_THRESHOLD: float = 0.6

    # 数据集类别映射
    CLASS_MAPPING: dict = {"pore": 0, "crack": 1}
    VAL_SPLIT_RATIO: float = 0.2  # 验证集占比

    # 文件上传
    UPLOAD_CHUNK_SIZE: int = 1024 * 1024  # 1MB


settings = Settings()