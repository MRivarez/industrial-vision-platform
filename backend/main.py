import logging
import traceback
from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from starlette.middleware.cors import CORSMiddleware
from app.core.config import settings

from app.api.v1_auth import router as auth_router
from app.api.v1_dataset import router as dataset_router
from app.api.v1_inference import router as inference_router
from app.api.v1_audit import router as audit_router
from app.api.v1_train import router as train_router
from app.api.v1_admin import router as admin_router

logger = logging.getLogger("app")

app = FastAPI(
    title="工业智能无损检测平台API",
    description="人机协同与多模态视觉算法基座",
    version=settings.VERSION
)


@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    """兜底异常处理：捕获所有未处理的异常，返回统一 JSON 格式"""
    logger.error(f"Unhandled exception: {traceback.format_exc()}")
    return JSONResponse(
        status_code=500,
        content={
            "code": "INTERNAL_ERROR",
            "detail": str(exc) if settings.DEBUG else "服务器内部错误，请联系管理员",
        },
    )


app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 挂载路由
app.include_router(auth_router, prefix="/api/v1/auth", tags=["Authentication"])
app.include_router(dataset_router, prefix="/api/v1/dataset", tags=["Dataset Flow"])
app.include_router(inference_router, prefix="/api/v1/inference", tags=["AI Inference"])
app.include_router(audit_router, prefix="/api/v1/audit", tags=["Quality Audit"])
app.include_router(train_router, prefix="/api/v1/train", tags=["MLOps Pipeline"])
app.include_router(admin_router, prefix="/api/v1/admin", tags=["System Admin"])

@app.get("/")
def root():
    return {"status": "Engine Standing By", "message": "系统底层已就绪，等待视觉模型挂载。"}


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(app, host=settings.API_HOST, port=settings.API_PORT)
