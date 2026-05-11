from pydantic import BaseModel, Field
from typing import List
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

class AnnotationSubmit(BaseModel):
    polygons: List[PolygonData]


class SubspaceADRequest(BaseModel):
    ref_image_id: int = Field(..., description="参考图(已封存资产)的数据库ID")
    threshold: float = Field(settings.SUBSPACE_DEFAULT_THRESHOLD, ge=0.1, le=0.95, description="异常阈值，0.1-0.95")
    save_result: bool = Field(False, description="是否将结果持久化到ImageRecord")