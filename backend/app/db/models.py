import enum
from datetime import datetime
from typing import List, Optional
from sqlalchemy import String, Integer, DateTime, Enum, ForeignKey, Text, Float
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship


class Base(DeclarativeBase):
    pass


# 定义图像状态机的核心枚举
class ImageStatus(str, enum.Enum):
    UPLOADED = "uploaded"  # 已上传，未处理
    AUTO_ANNOTATED = "auto_annotated"  # AI已预标注（绿灯通行）
    REQUIRE_MANUAL = "require_manual"  # 疑难杂症，AI拦截要求人工接入（红灯拦截）
    PENDING_AUDIT = "pending_audit"  # 人工已修改，等待审计员审核
    TRAINING_READY = "training_ready"  # 审核通过，高质量数据资产封存，可用于训练
    REJECTED = "rejected"  # 审核打回，需要重新标注
    GOOD_SAMPLE = "good_sample"  # 无缺陷良品，审核通过，不参与训练


class UserRole(str, enum.Enum):
    OPERATOR = "operator"  # 产线业务员 (标注与修正)
    AUDITOR = "auditor"  # 质检审计员 (审批与打回)
    ADMIN = "admin"  # 系统管理员 (模型割接与大盘调度)


class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    username: Mapped[str] = mapped_column(String(50), unique=True, index=True)
    hashed_password: Mapped[str] = mapped_column(String(255))
    role: Mapped[UserRole] = mapped_column(Enum(UserRole), default=UserRole.OPERATOR)
    is_active: Mapped[bool] = mapped_column(default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

    # 关联
    uploaded_images: Mapped[List["ImageRecord"]] = relationship(back_populates="uploader")
    audit_logs: Mapped[List["AuditLog"]] = relationship(back_populates="operator")


class ImageRecord(Base):
    __tablename__ = "image_records"

    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    batch_number: Mapped[str] = mapped_column(String(100), index=True)  # 产线批次号
    part_model: Mapped[str] = mapped_column(String(100))  # 工件型号
    display_name: Mapped[Optional[str]] = mapped_column(String(180), nullable=True, index=True)  # 面向用户的可读样本名称

    file_path: Mapped[str] = mapped_column(String(255), unique=True)  # 原始4K灰度图本地物理路径
    mask_path: Mapped[Optional[str]] = mapped_column(String(255))  # JSON格式的多边形掩码存储路径
    heatmap_path: Mapped[Optional[str]] = mapped_column(String(255))  # SubspaceAD生成的异常热力图路径

    status: Mapped[ImageStatus] = mapped_column(Enum(ImageStatus), default=ImageStatus.UPLOADED, index=True)
    ai_confidence: Mapped[Optional[float]] = mapped_column(Float)  # YOLO或AI引擎给出的综合置信度

    uploader_id: Mapped[int] = mapped_column(ForeignKey("users.id"))
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # 关联
    uploader: Mapped["User"] = relationship(back_populates="uploaded_images")
    audits: Mapped[List["AuditLog"]] = relationship(back_populates="image")


class AuditLog(Base):
    """
    全链路行为审计表：记录数据从上传到封存的每一次重要状态变更，确保数据无污染且可溯源。
    """
    __tablename__ = "audit_logs"

    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    image_id: Mapped[Optional[int]] = mapped_column(ForeignKey("image_records.id"), nullable=True)
    operator_id: Mapped[int] = mapped_column(ForeignKey("users.id"))

    action: Mapped[str] = mapped_column(String(50))  # 动作类别 (如: ai_infer, manual_edit, audit_pass, model_deploy, model_discard)
    previous_status: Mapped[Optional[ImageStatus]] = mapped_column(Enum(ImageStatus), nullable=True)
    new_status: Mapped[Optional[ImageStatus]] = mapped_column(Enum(ImageStatus), nullable=True)

    remarks: Mapped[Optional[str]] = mapped_column(Text)  # 审计员打回时的指导意见，或算法拦截的红警原因
    timestamp: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

    # 关联
    image: Mapped["ImageRecord"] = relationship(back_populates="audits")
    operator: Mapped["User"] = relationship(back_populates="audit_logs")
