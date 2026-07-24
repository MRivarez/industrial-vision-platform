from pydantic import BaseModel, Field, model_validator
from typing import List, Literal, Optional
from app.db.models import UserRole
from app.core.config import settings


class Token(BaseModel):
    access_token: str
    token_type: str
    role: str
    username: str


class UserCreate(BaseModel):
    # 强制限制用户名长度，防止数据库溢出
    username: str = Field(..., min_length=3, max_length=50, description="用户名长度需在3-50之间")

    # 强制限制密码最大长度为72（对应bcrypt的72bytes限制）
    # 同时设置最小长度，防止弱口令
    password: str = Field(..., min_length=4, max_length=72, description="密码最长不能超过72个字符/字节")

    role: UserRole = UserRole.OPERATOR


class PointPrompt(BaseModel):
    x: int
    y: int

class PolygonData(BaseModel):
    label: str = Field(..., description="缺陷类别，如 'pore'(气孔) 或 'crack'(裂缝)")
    points: List[List[float]]  # 嵌套坐标数组 [[x, y], [x, y], ...]
    geometry: Literal["polygon", "polyline"] = Field("polygon", description="标注几何类型：polygon=闭合区域，polyline=裂纹中心线")
    width_px: Optional[float] = Field(None, ge=1, le=200, description="裂纹中心线膨胀为dense mask时使用的真实图像像素宽度")
    source: Optional[str] = Field(None, description="标注来源，如 manual/sam/unet/yolo/subspace")

    @model_validator(mode="after")
    def validate_geometry(self):
        if self.geometry == "polyline":
            if self.label != "crack":
                raise ValueError("polyline geometry is only supported for crack annotations")
            if len(self.points) < 2:
                raise ValueError("crack centerline requires at least 2 points")
            if self.width_px is None:
                self.width_px = 5.0
        elif len(self.points) < 3:
            raise ValueError("polygon annotation requires at least 3 points")
        return self

class AnnotationSubmit(BaseModel):
    polygons: List[PolygonData]


class ImageRenameRequest(BaseModel):
    display_name: str = Field(..., min_length=1, max_length=180, description="面向用户展示的样本名称")


class SubspaceADContour(BaseModel):
    label: Optional[str] = "anomaly"
    score: Optional[float] = None
    points: List[List[int]] = Field(..., min_length=3)


class SubspaceADSaveRequest(BaseModel):
    heatmap_base64: str = Field(..., min_length=1, description="当前分析生成的热力图Data URL或base64 PNG")
    anomaly_score: float = Field(..., ge=0, le=1, description="异常评分")
    defect_contours: List[SubspaceADContour] = Field(default_factory=list, description="当前分析生成的异常轮廓")


class SubspaceADRequest(BaseModel):
    ref_image_id: Optional[int] = Field(None, description="单张参考图(已封存资产)的数据库ID，兼容旧前端")
    ref_image_ids: Optional[List[int]] = Field(None, min_length=1, max_length=20, description="多张正常参考图的数据库ID列表")
    threshold: float = Field(settings.SUBSPACE_DEFAULT_THRESHOLD, ge=0.1, le=0.95, description="异常阈值，0.1-0.95")
    save_result: bool = Field(False, description="是否将结果持久化到ImageRecord")

    @model_validator(mode="after")
    def normalize_reference_ids(self):
        has_single = self.ref_image_id is not None
        has_multi = self.ref_image_ids is not None
        if not has_single and not has_multi:
            raise ValueError("ref_image_id or ref_image_ids is required")
        if has_single and not has_multi:
            self.ref_image_ids = [self.ref_image_id]
        if self.ref_image_ids is not None:
            deduped_ids = []
            for ref_id in self.ref_image_ids:
                if ref_id not in deduped_ids:
                    deduped_ids.append(ref_id)
            self.ref_image_ids = deduped_ids
            self.ref_image_id = deduped_ids[0]
        return self
