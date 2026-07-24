import os
import uuid
import json
import aiofiles
from datetime import datetime
from fastapi import APIRouter, Depends, UploadFile, File, Form, HTTPException, status
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session
from sqlalchemy.sql import select

from app.db.database import get_db, DATA_DIR
from app.db.models import User, ImageRecord, ImageStatus, AuditLog
from app.api.v1_auth import get_current_user
from app.api.schemas import AnnotationSubmit, ImageRenameRequest
from app.engine.image_io import ImageFileError, validate_image_file

router = APIRouter()

# 所有的原图必须且只能存放在这里
RAW_IMAGES_DIR = os.path.join(DATA_DIR, "raw_images")
os.makedirs(RAW_IMAGES_DIR, exist_ok=True)

# 确立掩码文件的物理存储边界
ANNOTATIONS_DIR = os.path.join(DATA_DIR, "annotations")
os.makedirs(ANNOTATIONS_DIR, exist_ok=True)


@router.post("/upload")
async def upload_image(
        # 强制要求业务员在上传时附带产线批次号和工件型号
        batch_number: str = Form(..., description="产线批次号 (如: Batch-202605)"),
        part_model: str = Form(..., description="工件型号 (如: Gear-V2)"),
        display_name: str = Form(..., description="面向用户展示的样本名称"),
        file: UploadFile = File(...),
        db: Session = Depends(get_db),
        # 没有有效Token绝对不准上传
        current_user: User = Depends(get_current_user)
):
    # 1. 拒绝非图片文件
    if not file.content_type.startswith("image/"):
        raise HTTPException(status_code=400, detail="系统拦截：仅允许上传图像格式文件")

    # 2. 构造防碰撞物理路径 (UUID + 时间戳)
    file_ext = file.filename.split(".")[-1]
    unique_filename = f"{uuid.uuid4().hex[:8]}_{datetime.now().strftime('%Y%m%d%H%M%S')}.{file_ext}"
    file_path = os.path.join(RAW_IMAGES_DIR, unique_filename)

    # 3. 异步流式写入：应对4K大图，分块读取，绝不阻塞主线程
    try:
        async with aiofiles.open(file_path, 'wb') as out_file:
            while content := await file.read(1024 * 1024):  # 每次只读写 1MB 的 Chunk
                await out_file.write(content)
    except Exception as e:
        if os.path.exists(file_path):
            os.remove(file_path)
        raise HTTPException(status_code=500, detail=f"文件物理落盘失败: {str(e)}")

    try:
        validate_image_file(file_path)
    except ImageFileError as e:
        if os.path.exists(file_path):
            os.remove(file_path)
        raise HTTPException(status_code=400, detail=str(e))

    # 4. 数据库事务：原子性写入资产与审计日志
    try:
        # 创建底层资产记录
        normalized_display_name = display_name.strip()
        if not normalized_display_name:
            raise HTTPException(status_code=422, detail="样本名称不能为空")

        new_image = ImageRecord(
            batch_number=batch_number,
            part_model=part_model,
            display_name=normalized_display_name,
            file_path=file_path,
            status=ImageStatus.UPLOADED,
            uploader_id=current_user.id
        )
        db.add(new_image)
        db.flush()  # 刷新事务获取新生成的image.id，但不最终提交

        # 创建防篡改的审计日志
        audit_log = AuditLog(
            image_id=new_image.id,
            operator_id=current_user.id,
            action="upload_image",
            previous_status=ImageStatus.UPLOADED,
            new_status=ImageStatus.UPLOADED,
            remarks="Operator uploaded raw CT image."
        )
        db.add(audit_log)

        # 共同提交
        db.commit()
        db.refresh(new_image)

        return {
            "msg": "图像上传成功，资产已封存",
            "image_id": new_image.id,
            "status": new_image.status
        }
    except Exception as e:
        db.rollback()  # 若数据库报错，立刻回滚事务，防止脏数据产生
        if os.path.exists(file_path):
            os.remove(file_path)  # 清理掉已经写在硬盘上的孤儿文件
        raise HTTPException(status_code=500, detail=f"数据库归档失败: {str(e)}")


@router.get("/list")
async def get_image_list(
        db: Session = Depends(get_db),
        current_user: User = Depends(get_current_user)
):
    """获取工作台侧边栏的图像资产列表（按用户隔离）"""
    from app.db.models import UserRole
    # admin 可以查看所有图像；operator/auditor 只能查看自己上传的
    query = select(ImageRecord).order_by(ImageRecord.created_at.desc())
    if current_user.role not in (UserRole.ADMIN,):
        query = query.where(ImageRecord.uploader_id == current_user.id)

    records = db.execute(query).scalars().all()

    return {
        "data": [
            {
                "id": r.id,
                "batch_number": r.batch_number,
                "display_name": r.display_name or r.batch_number,
                "part_model": r.part_model,
                "status": r.status.value,
                "created_at": r.created_at.strftime("%Y-%m-%d %H:%M")
            } for r in records
        ]
    }


@router.patch("/rename/{image_id}")
async def rename_image(
        image_id: int,
        payload: ImageRenameRequest,
        db: Session = Depends(get_db),
        current_user: User = Depends(get_current_user)
):
    """更新展示名称；保留内部批次号、文件路径和历史标注不变。"""
    from app.db.models import UserRole

    image = db.execute(select(ImageRecord).where(ImageRecord.id == image_id)).scalar_one_or_none()
    if not image:
        raise HTTPException(status_code=404, detail="图像资产不存在")
    if current_user.role != UserRole.ADMIN and image.uploader_id != current_user.id:
        raise HTTPException(status_code=403, detail="无权修改该样本名称")

    display_name = payload.display_name.strip()
    if not display_name:
        raise HTTPException(status_code=422, detail="样本名称不能为空")
    previous_name = image.display_name or image.batch_number
    if display_name == previous_name:
        return {"msg": "样本名称未变更", "display_name": display_name}

    try:
        image.display_name = display_name
        db.add(AuditLog(
            image_id=image.id,
            operator_id=current_user.id,
            action="rename_image",
            previous_status=image.status,
            new_status=image.status,
            remarks=f"display_name: {previous_name} -> {display_name}",
        ))
        db.commit()
        return {"msg": "样本名称已更新", "display_name": display_name}
    except Exception as exc:
        db.rollback()
        raise HTTPException(status_code=500, detail=f"更新样本名称失败: {str(exc)}")


@router.get("/view/{image_id}")
async def view_image(image_id: int, db: Session = Depends(get_db)):
    """
    提供给前端Fabric.js加载底图的物理通道。
    为了前端img src加载方便，此只读接口暂不强制校验Token，
    但在严格部署时应改为前端携带Token请求Blob数据。
    """
    image = db.execute(select(ImageRecord).where(ImageRecord.id == image_id)).scalar_one_or_none()
    if not image or not os.path.exists(image.file_path):
        raise HTTPException(status_code=404, detail="物理文件已丢失或不存在")

    return FileResponse(image.file_path)


@router.post("/save-annotations/{image_id}")
async def save_annotations(
        image_id: int,
        payload: AnnotationSubmit,
        db: Session = Depends(get_db),
        current_user: User = Depends(get_current_user)
):
    """接收前端画板的掩码坐标，落盘为JSON，并推进状态机"""
    image = db.execute(select(ImageRecord).where(ImageRecord.id == image_id)).scalar_one_or_none()
    if not image:
        raise HTTPException(status_code=404, detail="图像资产不存在")

    # 1. 物理落盘：先清理旧掩码文件，防止孤儿文件积累
    if image.mask_path and os.path.exists(image.mask_path):
        try:
            os.remove(image.mask_path)
        except OSError:
            pass  # 删除失败不阻塞主流程，记录即可

    json_filename = f"mask_{image_id}.json"  # 固定文件名，覆盖式更新
    json_path = os.path.join(ANNOTATIONS_DIR, json_filename)

    try:
        with open(json_path, 'w', encoding='utf-8') as f:
            json.dump([p.model_dump() for p in payload.polygons], f, ensure_ascii=False, indent=2)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"掩码文件写入失败: {str(e)}")

    # 2. 数据库事务：更新资产状态与审计日志
    try:
        old_status = image.status
        image.mask_path = json_path
        image.status = ImageStatus.PENDING_AUDIT  # 状态流转：提交给审计员审核

        audit_log = AuditLog(
            image_id=image.id,
            operator_id=current_user.id,
            action="submit_annotation",
            previous_status=old_status,
            new_status=ImageStatus.PENDING_AUDIT,
            remarks=f"业务员提交了 {len(payload.polygons)} 个缺陷标注"
        )
        db.add(audit_log)
        db.commit()

        return {"msg": "标注数据已封存，等待质检审计"}
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=500, detail=f"状态机流转失败: {str(e)}")


@router.get("/rejection-reason/{image_id}")
async def get_rejection_reason(
        image_id: int,
        db: Session = Depends(get_db),
        current_user: User = Depends(get_current_user)
):
    """获取最近一次驳回该图像的审计意见（仅图像所有者或admin可查）"""
    from app.db.models import UserRole
    image = db.execute(select(ImageRecord).where(ImageRecord.id == image_id)).scalar_one_or_none()
    if not image:
        raise HTTPException(status_code=404, detail="图像资产不存在")

    # 用户隔离：非 admin 只能查看自己上传的图像
    if current_user.role != UserRole.ADMIN and image.uploader_id != current_user.id:
        raise HTTPException(status_code=403, detail="无权限查看此资产")

    # 查找最近一条 audit_reject 日志
    log = db.execute(
        select(AuditLog)
        .where(AuditLog.image_id == image_id, AuditLog.action == "audit_reject")
        .order_by(AuditLog.timestamp.desc())
    ).scalar_one_or_none()

    if not log:
        return {"reason": None, "auditor": None, "timestamp": None}

    # 查询审计员用户名
    from app.db.models import User as UserModel
    auditor = db.execute(select(UserModel).where(UserModel.id == log.operator_id)).scalar_one_or_none()

    return {
        "reason": log.remarks,
        "auditor": auditor.username if auditor else "未知",
        "timestamp": log.timestamp.strftime("%Y-%m-%d %H:%M")
    }

@router.get("/mask-data/{image_id}")
async def get_dataset_mask_data(
        image_id: int,
        db: Session = Depends(get_db),
        current_user: User = Depends(get_current_user)
):
    """读取JSON掩码文件（图像所有者或admin可访问）"""
    from app.db.models import UserRole
    image = db.execute(select(ImageRecord).where(ImageRecord.id == image_id)).scalar_one_or_none()
    if not image or not image.mask_path or not os.path.exists(image.mask_path):
        return {"data": []}

    # 用户隔离：非 admin/auditor 只能查看自己上传的图像
    if current_user.role not in (UserRole.ADMIN, UserRole.AUDITOR) and image.uploader_id != current_user.id:
        raise HTTPException(status_code=403, detail="无权限查看此资产")

    try:
        with open(image.mask_path, 'r', encoding='utf-8') as f:
            mask_data = json.load(f)
        return {"data": mask_data}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"掩码文件解析失败: {str(e)}")


@router.post("/submit-good/{image_id}")
async def submit_good_sample(
        image_id: int,
        db: Session = Depends(get_db),
        current_user: User = Depends(get_current_user)
):
    """业务员确认图片无缺陷，跳过标注直接提交审核"""
    image = db.execute(select(ImageRecord).where(ImageRecord.id == image_id)).scalar_one_or_none()
    if not image:
        raise HTTPException(status_code=404, detail="图像资产不存在")

    # 仅允许从待标注/驳回状态提交
    allowed = {ImageStatus.UPLOADED, ImageStatus.AUTO_ANNOTATED, ImageStatus.REJECTED}
    if image.status not in allowed:
        raise HTTPException(status_code=400, detail=f"当前状态({image.status.value})不允许提交良品")

    try:
        old_status = image.status
        image.status = ImageStatus.PENDING_AUDIT

        audit_log = AuditLog(
            image_id=image.id,
            operator_id=current_user.id,
            action="submit_good_sample",
            previous_status=old_status,
            new_status=ImageStatus.PENDING_AUDIT,
            remarks="无缺陷良品，提交审核"
        )
        db.add(audit_log)
        db.commit()

        return {"msg": "良品已提交审核", "status": image.status.value}
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=500, detail=f"提交失败: {str(e)}")
