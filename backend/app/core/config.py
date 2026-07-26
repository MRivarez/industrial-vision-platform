import os
from pydantic import field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

_BACKEND_DIR = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
_MODELS_DIR = os.path.join(_BACKEND_DIR, "models")
_DEV_SECRET_KEY = "dev-only-change-me"


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=os.path.join(_BACKEND_DIR, ".env"), env_file_encoding="utf-8")

    PROJECT_NAME: str = "Industrial Vision Platform"
    VERSION: str = "2.0.0"
    DEBUG: bool = True
    API_HOST: str = "127.0.0.1"
    API_PORT: int = 9001

    # JWT / Auth
    SECRET_KEY: str = _DEV_SECRET_KEY
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60
    INIT_KEY: str = ""

    # CORS
    CORS_ORIGINS: list[str] = ["http://localhost:3000", "http://127.0.0.1:3000", "http://localhost:5173", "http://localhost:9001", "http://127.0.0.1:9001"]

    @field_validator("CORS_ORIGINS", mode="before")
    @classmethod
    def parse_cors_origins(cls, value):
        if isinstance(value, str):
            return [origin.strip() for origin in value.split(",") if origin.strip()]
        return value

    @model_validator(mode="after")
    def validate_security_settings(self):
        if not self.DEBUG:
            if self.SECRET_KEY == _DEV_SECRET_KEY or len(self.SECRET_KEY) < 32:
                raise ValueError("生产环境必须配置长度不少于32位的 SECRET_KEY")
            if not self.INIT_KEY or len(self.INIT_KEY) < 16:
                raise ValueError("生产环境必须配置长度不少于16位的 INIT_KEY")
            if "*" in self.CORS_ORIGINS:
                raise ValueError("生产环境禁止使用通配符 CORS_ORIGINS")
        return self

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

    # U-Net训练参数
    UNET_EPOCHS: int = 80
    UNET_IMAGE_SIZE: int = 512
    UNET_BATCH_SIZE: int = 4
    UNET_LR: float = 1e-4
    UNET_BASE_CHANNELS: int = 32
    UNET_MIN_AREA: int = 20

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
    SUBSPACE_CONTOUR_BLUR_SIZE: int = 5
    SUBSPACE_MORPH_KERNEL_SIZE: int = 3
    SUBSPACE_CONTOUR_APPROX_EPS_RATIO: float = 0.02
    SUBSPACE_MAX_CONTOURS: int = 20

    # 数据集类别映射
    CLASS_MAPPING: dict = {"pore": 0, "crack": 1}
    VAL_SPLIT_RATIO: float = 0.2  # 验证集占比
    TEST_SPLIT_RATIO: float = 0.1  # 测试集占比
    SPLIT_RANDOM_SEED: int = 42
    QUALITY_MIN_POLYGON_POINTS: int = 3

    # 文件上传
    UPLOAD_CHUNK_SIZE: int = 1024 * 1024  # 1MB


settings = Settings()
