from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from sqlalchemy import select, func
from pydantic import BaseModel, Field
from typing import Optional

from app.db.database import get_db
from app.db.models import User, UserRole, ImageRecord, AuditLog
from app.api.v1_auth import get_current_user
from app.core.security import get_password_hash

router = APIRouter()


# ── 权限守卫：仅 admin 可通过 ──────────────────────────────────────
def require_admin(current_user: User = Depends(get_current_user)) -> User:
    """角色守卫：仅系统管理员可访问"""
    if current_user.role != UserRole.ADMIN:
        raise HTTPException(status_code=403, detail="权限不足：此操作仅限系统管理员")
    return current_user


# ── 请求/响应模型 ─────────────────────────────────────────────────
class UserCreateByAdmin(BaseModel):
    username: str = Field(..., min_length=3, max_length=50)
    password: str = Field(..., min_length=4, max_length=72)
    role: UserRole = UserRole.OPERATOR


class UserUpdateByAdmin(BaseModel):
    role: Optional[UserRole] = None
    is_active: Optional[bool] = None
    password: Optional[str] = Field(None, min_length=4, max_length=72)


# ── 用户列表 ──────────────────────────────────────────────────────
@router.get("/users")
async def list_users(
    db: Session = Depends(get_db),
    _: User = Depends(require_admin)
):
    """获取所有用户列表"""
    users = db.execute(select(User).order_by(User.created_at.asc())).scalars().all()
    return {
        "data": [
            {
                "id": u.id,
                "username": u.username,
                "role": u.role.value,
                "is_active": u.is_active,
                "created_at": u.created_at.strftime("%Y-%m-%d %H:%M"),
            }
            for u in users
        ]
    }


# ── 创建用户 ──────────────────────────────────────────────────────
@router.post("/users")
async def create_user(
    user_in: UserCreateByAdmin,
    db: Session = Depends(get_db),
    _: User = Depends(require_admin)
):
    """管理员创建新用户"""
    existing = db.execute(select(User).where(User.username == user_in.username)).scalar_one_or_none()
    if existing:
        raise HTTPException(status_code=400, detail="用户名已存在")

    new_user = User(
        username=user_in.username,
        hashed_password=get_password_hash(user_in.password),
        role=user_in.role,
        is_active=True,
    )
    db.add(new_user)
    db.commit()
    db.refresh(new_user)
    return {"msg": "用户创建成功", "id": new_user.id, "username": new_user.username}


# ── 更新用户（角色/状态/密码） ────────────────────────────────────
@router.patch("/users/{user_id}")
async def update_user(
    user_id: int,
    payload: UserUpdateByAdmin,
    db: Session = Depends(get_db),
    current_admin: User = Depends(require_admin)
):
    """更新指定用户的角色、启用状态或密码"""
    user = db.execute(select(User).where(User.id == user_id)).scalar_one_or_none()
    if not user:
        raise HTTPException(status_code=404, detail="用户不存在")
    if user.id == current_admin.id:
        raise HTTPException(status_code=400, detail="不能修改自身账号的核心属性")

    if payload.role is not None:
        user.role = payload.role
    if payload.is_active is not None:
        user.is_active = payload.is_active
    if payload.password is not None:
        user.hashed_password = get_password_hash(payload.password)

    db.commit()
    return {"msg": "用户信息已更新"}


# ── 删除用户 ──────────────────────────────────────────────────────
@router.delete("/users/{user_id}")
async def delete_user(
    user_id: int,
    db: Session = Depends(get_db),
    current_admin: User = Depends(require_admin)
):
    """删除指定用户。
    若该用户仍有关联的图像资产或审计日志，拒绝物理删除以保护数据源头。
    """
    user = db.execute(select(User).where(User.id == user_id)).scalar_one_or_none()
    if not user:
        raise HTTPException(status_code=404, detail="用户不存在")
    if user.id == current_admin.id:
        raise HTTPException(status_code=400, detail="不能删除自身账号")

    # 检查是否有关联的图像资产（uploader_id 引用）
    image_count = db.execute(
        select(func.count()).select_from(ImageRecord).where(ImageRecord.uploader_id == user_id)
    ).scalar()

    # 检查是否有关联的审计日志（operator_id 引用）
    audit_count = db.execute(
        select(func.count()).select_from(AuditLog).where(AuditLog.operator_id == user_id)
    ).scalar()

    if image_count > 0 or audit_count > 0:
        raise HTTPException(
            status_code=409,
            detail=(
                f"该用户关联了 {image_count} 个图像资产、{audit_count} 条审计日志，"
                f"为保护数据源头记录无法物理删除。建议改为“停用该账号”操作。"
            )
        )

    db.delete(user)
    db.commit()
    return {"msg": f"用户 {user.username} 已删除"}


# ── 操作日志（仅 admin 可查） ─────────────────────────────────────
@router.get("/logs")
async def get_operation_logs(
    limit: int = 100,
    offset: int = 0,
    db: Session = Depends(get_db),
    _: User = Depends(require_admin)
):
    """全链路操作日志：联表返回操作员、动作、资产批次、前后状态、备注"""
    from app.db.models import AuditLog, ImageRecord
    from sqlalchemy import desc

    logs = db.execute(
        select(AuditLog)
        .order_by(desc(AuditLog.timestamp))
        .limit(limit)
        .offset(offset)
    ).scalars().all()

    result = []
    for log in logs:
        # 查询操作员用户名
        operator = db.execute(select(User).where(User.id == log.operator_id)).scalar_one_or_none()
        # 查询关联资产批次号
        image = db.execute(select(ImageRecord).where(ImageRecord.id == log.image_id)).scalar_one_or_none()

        result.append({
            "id": log.id,
            "timestamp": log.timestamp.strftime("%Y-%m-%d %H:%M:%S"),
            "operator": operator.username if operator else "已删除",
            "operator_role": operator.role.value if operator else "-",
            "action": log.action,
            "image_id": log.image_id,
            "batch_number": image.batch_number if image else "已删除",
            "previous_status": log.previous_status.value if log.previous_status else "-",
            "new_status": log.new_status.value if log.new_status else "-",
            "remarks": log.remarks or "",
        })

    # 总数用于分页
    total = db.execute(select(func.count()).select_from(AuditLog)).scalar()
    return {"data": result, "total": total}

