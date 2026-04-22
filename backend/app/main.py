from fastapi import FastAPI, Request, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.exceptions import RequestValidationError
from contextlib import asynccontextmanager

from app.config import settings
from app.database import init_db
from app.utils.file_handler import ensure_directories

from app.routers import (
    auth,
    data_inflow,
    processing,
    inference,
    explanation,
    results,
    admin
)


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    ensure_directories()
    yield


app = FastAPI(
    title=settings.APP_NAME,
    version="1.0.0",
    description="多组学癌症辅助诊断系统 - 后端API",
    lifespan=lifespan
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request: Request, exc: RequestValidationError):
    return JSONResponse(
        status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
        content={
            "detail": "请求参数验证失败",
            "errors": exc.errors()
        }
    )


@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content={
            "detail": f"服务器内部错误: {str(exc)}"
        }
    )


app.include_router(auth.router, prefix="/api")
app.include_router(data_inflow.router, prefix="/api")
app.include_router(processing.router, prefix="/api")
app.include_router(inference.router, prefix="/api")
app.include_router(explanation.router, prefix="/api")
app.include_router(results.router, prefix="/api")
app.include_router(admin.router, prefix="/api")


@app.get("/")
async def root():
    return {
        "name": settings.APP_NAME,
        "version": "1.0.0",
        "status": "running",
        "docs": "/docs",
        "redoc": "/redoc"
    }


@app.get("/health")
async def health_check():
    return {
        "status": "healthy",
        "message": "系统运行正常"
    }
