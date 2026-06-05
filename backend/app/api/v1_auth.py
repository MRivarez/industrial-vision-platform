from datetime import datetime, timedelta
from fastapi import APIRouter, Depends, HTTPException, status, Header
from fastapi.security import OAuth2PasswordRequestForm, OAuth2PasswordBearer
from sqlalchemy.orm import Session
from sqlalchemy import select
import jwt

from app.db.database import get_db
from app.db.models import User
from app.core.security import verify_password, create_access_token, get_password_hash
from app.core.config import settings
from app.api.schemas import Token, UserCreate

router = APIRouter()
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="api/v1/auth/login")


# 全局拦截器  未来的上传图片、调用模型接口，都要强依赖此函数来获取当前用户
async def get_current_user(token: str = Depends(oauth2_scheme), db: Session = Depends(get_db)):
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="凭据无效或已过期",
        headers={"WWW-Authenticate": "Bearer"},
    )
    try:
        payload = jwt.decode(token, settings.SECRET_KEY, algorithms=[settings.ALGORITHM])
        username: str = payload.get("sub")
        if username is None:
            raise credentials_exception
    except jwt.PyJWTError:
        raise credentials_exception

    # SQLAlchemy 2.0标准查询语法
    user = db.execute(select(User).where(User.username == username)).scalar_one_or_none()
    if user is None:
        raise credentials_exception
    if not user.is_active:
        raise HTTPException(status_code=400, detail="用户已被停用")
    return user


@router.post("/login", response_model=Token)
async def login_for_access_token(form_data: OAuth2PasswordRequestForm = Depends(), db: Session = Depends(get_db)):
    user = db.execute(select(User).where(User.username == form_data.username)).scalar_one_or_none()

    if not user or not verify_password(form_data.password, user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="用户名或密码错误",
            headers={"WWW-Authenticate": "Bearer"},
        )

    access_token_expires = timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
    access_token = create_access_token(
        data={"sub": user.username, "role": user.role.value},
        expires_delta=access_token_expires
    )
    return {
        "access_token": access_token,
        "token_type": "bearer",
        "role": user.role.value,
        "username": user.username,
    }


@router.get("/me")
async def get_current_user_info(current_user: User = Depends(get_current_user)):
    """返回当前Token对应的用户信息，供前端刷新状态或验证Token有效性"""
    return {
        "id": current_user.id,
        "username": current_user.username,
        "role": current_user.role.value,
        "is_active": current_user.is_active,
    }


@router.post("/init-admin")
def create_initial_admin(
    user_in: UserCreate,
    db: Session = Depends(get_db),
    x_init_key: str = Header(..., description="初始化保护密钥，通过 X-Init-Key 请求头传入"),
):
    """
    工程初始化使用的接口，用于创建第一个管理员账号。
    必须在请求头中携带正确的X-Init-Key才能调用。
    若数据库中已存在任意用户，则拒绝创建（防止越权）。
    """
    # 1. 校验保护密钥
    if not settings.INIT_KEY:
        raise HTTPException(status_code=503, detail="系统未配置初始化密钥，拒绝初始化")
    if x_init_key != settings.INIT_KEY:
        raise HTTPException(status_code=403, detail="初始化密钥错误，拒绝访问")

    # 2. 若数据库中已有用户，禁止再次调用（防止生产环境被滥用）
    existing_user_count = db.execute(select(User)).scalars().first()
    if existing_user_count is not None:
        raise HTTPException(status_code=403, detail="系统已完成初始化，禁止重复创建账号")

    # 3. 检查用户名唯一性
    user = db.execute(select(User).where(User.username == user_in.username)).scalar_one_or_none()
    if user:
        raise HTTPException(status_code=400, detail="用户已存在")

    hashed_pwd = get_password_hash(user_in.password)
    new_user = User(username=user_in.username, hashed_password=hashed_pwd, role=user_in.role)
    db.add(new_user)
    db.commit()
    return {"msg": "初始账号创建成功"}
