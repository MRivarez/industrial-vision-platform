import os
import json
import shutil
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from sqlalchemy import select

from app.db.database import get_db, DATA_DIR
from app.db.models import User, ImageRecord, ImageStatus, AuditLog, UserRole
from app.engine.data_pipeline import sync_augmented_assets
from app.api.v1_auth import get_current_user

GOOD_DIR = os.path.join(DATA_DIR, "good")
os.makedirs(GOOD_DIR, exist_ok=True)

router = APIRouter()


def require_auditor(current_user: User = Depends(get_current_user)) -> User:
    """角色守卫：只有 auditor 和 admin 才能通过"""
    if current_user.role not in (UserRole.AUDITOR, UserRole.ADMIN):
        raise HTTPException(status_code=403, detail="权限不足：此操作仅限质检审计员或管理员")
    return current_user


@router.get("/pending-list")
async def get_pending_audits(
        db: Session = Depends(get_db),
        current_user: User = Depends(require_auditor)
):
    """获取所有处于待审计状态的图像资产"""
    records = db.execute(
        select(ImageRecord).where(ImageRecord.status == ImageStatus.PENDING_AUDIT).order_by(
            ImageRecord.updated_at.asc())
    ).scalars().all()

    return {
        "data": [
            {
                "id": r.id,
                "batch_number": r.batch_number,
                "part_model": r.part_model,
                "has_mask": bool(r.mask_path),
                "created_at": r.created_at.strftime("%Y-%m-%d %H:%M")
            } for r in records
        ]
    }


@router.get("/mask-data/{image_id}")
async def get_mask_data(
        image_id: int,
        db: Session = Depends(get_db),
        current_user: User = Depends(require_auditor)
):
    """读取JSON掩码文件，返回给前端渲染（仅审计员可访问）"""
    image = db.execute(select(ImageRecord).where(ImageRecord.id == image_id)).scalar_one_or_none()
    if not image:
        raise HTTPException(status_code=404, detail="资产不存在")
    if not image.mask_path or not os.path.exists(image.mask_path):
        return {"data": []}  # 良品无掩码，返回空数组

    try:
        with open(image.mask_path, 'r', encoding='utf-8') as f:
            mask_data = json.load(f)
        return {"data": mask_data}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"掩码文件解析失败: {str(e)}")


@router.post("/review/{image_id}")
async def review_annotation(
        image_id: int,
        action: str,  # "approve" 或 "reject"
        remarks: str = "",
        db: Session = Depends(get_db),
        current_user: User = Depends(require_auditor)  # ← 角色守卫：operator 无法触达
):
    """执行审计割接：通过入库或打回重标（仅审计员/管理员可操作）"""
    image = db.execute(select(ImageRecord).where(ImageRecord.id == image_id)).scalar_one_or_none()
    if not image:
        raise HTTPException(status_code=404, detail="资产不存在")

    old_status = image.status
    if action == "approve":
        # 有标注 → 训练就绪；无标注（良品提交）→ 良品
        if image.mask_path:
            image.status = ImageStatus.TRAINING_READY
            final_remark = remarks or "审核通过，高质量数据资产已封存"
        else:
            image.status = ImageStatus.GOOD_SAMPLE
            final_remark = remarks or "良品审核通过，已归档至good文件夹"
            # 复制到 good 文件夹
            if os.path.exists(image.file_path):
                ext = os.path.splitext(image.file_path)[1]
                good_name = f"good_{image.id}_{image.batch_number}{ext}"
                good_path = os.path.join(GOOD_DIR, good_name)
                try:
                    shutil.copy2(image.file_path, good_path)
                except OSError:
                    pass  # 复制失败不阻塞审核流程
        audit_action = "audit_pass"
    elif action == "reject":
        image.status = ImageStatus.REJECTED
        audit_action = "audit_reject"
        final_remark = remarks or "掩码不贴合，打回重标"
    else:
        raise HTTPException(status_code=400, detail="非法审计指令")

    try:
        audit_log = AuditLog(
            image_id=image.id,
            operator_id=current_user.id,
            action=audit_action,
            previous_status=old_status,
            new_status=image.status,
            remarks=final_remark
        )
        db.add(audit_log)
        db.commit()
        return {"msg": final_remark, "new_status": image.status}
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=500, detail=f"审计状态机流转失败: {str(e)}")


@router.get("/all-assets")
async def get_all_assets(
        db: Session = Depends(get_db),
        current_user: User = Depends(require_auditor)
):
    """获取所有图像资产的大盘（管理员看全部，审计员只看封存、驳回和待审）"""
    # 同步：确保目录下所有增强图片都已入库
    sync_augmented_assets(current_user.id)

    query = select(ImageRecord).order_by(ImageRecord.created_at.desc())
    
    if current_user.role == UserRole.AUDITOR:
        query = query.where(ImageRecord.status.in_([
            ImageStatus.TRAINING_READY,
            ImageStatus.GOOD_SAMPLE,
            ImageStatus.REJECTED,
            ImageStatus.PENDING_AUDIT
        ]))
        
    records = db.execute(query).scalars().all()
    
    # 获取所有用户的映射
    from app.db.models import User as UserModel
    users = {u.id: u.username for u in db.execute(select(UserModel)).scalars().all()}
    
    # 获取图像对应的最后一次审核人
    audit_logs = db.execute(
        select(AuditLog).where(AuditLog.action.in_(["audit_pass", "audit_reject"]))
    ).scalars().all()
    image_auditor_map = {log.image_id: log.operator_id for log in audit_logs}
    
    data = []
    for r in records:
        auditor_id = image_auditor_map.get(r.id)
        uploader_name = users.get(r.uploader_id, "未知")
        # 增强资产（AUG-前缀）：业务员=审计员=上传者
        is_augmented = r.batch_number.startswith("AUG-")
        if is_augmented:
            auditor_name = uploader_name
        else:
            auditor_name = users.get(auditor_id, "-") if auditor_id else "-"
        data.append({
            "id": r.id,
            "batch_number": r.batch_number,
            "part_model": r.part_model,
            "status": r.status.value,
            "created_at": r.created_at.strftime("%Y-%m-%d %H:%M"),
            "operator": uploader_name,
            "auditor": auditor_name
        })
    
    return {"data": data}


@router.delete("/asset/{image_id}")
async def delete_asset(
        image_id: int,
        db: Session = Depends(get_db),
        current_user: User = Depends(require_auditor)
):
    """物理删除资产及相关日志"""
    image = db.execute(select(ImageRecord).where(ImageRecord.id == image_id)).scalar_one_or_none()
    if not image:
        raise HTTPException(status_code=404, detail="资产不存在")
    
    # 物理删除文件
    if os.path.exists(image.file_path):
        try:
            os.remove(image.file_path)
        except OSError:
            pass
            
    if image.mask_path and os.path.exists(image.mask_path):
        try:
            os.remove(image.mask_path)
        except OSError:
            pass

    # 删除相关的 AuditLogs
    from app.db.models import AuditLog
    db.execute(AuditLog.__table__.delete().where(AuditLog.image_id == image_id))
    
    # 删除资产记录
    db.delete(image)
    db.commit()
    return {"msg": f"资产 {image.batch_number} 已物理删除"}