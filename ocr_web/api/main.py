"""FastAPI 应用入口

zhpt-ocr-server Python 实现
保持与 Java 版本的接口完全兼容
"""
import logging
import sys
from contextlib import asynccontextmanager
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from api.config import settings
from api.schemas import HealthResponse
from services.ocr_engine import ocr_engine

# 配置日志 - 确保输出到控制台
logging.basicConfig(
    level=getattr(logging, settings.log_level),
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.StreamHandler(sys.stdout)  # 明确输出到 stdout
    ],
    force=True  # 强制重新配置
)

logger = logging.getLogger(__name__)
logger.setLevel(getattr(logging, settings.log_level))  # 确保日志级别生效


@asynccontextmanager
async def lifespan(app: FastAPI):
    """
    应用生命周期管理

    启动时: 初始化 OCR 模型
    关闭时: 清理资源
    """
    # ==================== 启动阶段 ====================
    logger.info("=" * 60)
    logger.info("🚀 zhpt-ocr-server (Python) 正在启动...")
    logger.info(f"   版本: 1.0.0")
    logger.info(f"   端口: {settings.server_port}")
    logger.info(f"   GPU: {settings.ocr_use_gpu}")
    logger.info(f"   语言: {settings.ocr_lang}")
    logger.info("=" * 60)

    try:
        # 初始化 OCR 模型
        await ocr_engine.initialize()
        logger.info("✅ OCR 引擎初始化成功")
    except Exception as e:
        logger.error(f"❌ OCR 引擎初始化失败: {str(e)}")
        raise

    yield

    # ==================== 关闭阶段 ====================
    logger.info("🛑 zhpt-ocr-server 正在关闭...")


# 创建 FastAPI 应用
app = FastAPI(
    title="zhpt-ocr-server (Python)",
    description="OCR 文档识别服务 - Python 实现,兼容 Java 接口",
    version="1.0.0",
    lifespan=lifespan,
    docs_url="/docs",
    redoc_url="/redoc"
)


# ==================== 中间件配置 ====================

# CORS 中间件
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # 生产环境建议指定具体域名
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ==================== 全局异常处理 ====================

@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    """全局异常处理器"""
    logger.error(f"未处理的异常: {str(exc)}", exc_info=True)
    return JSONResponse(
        status_code=500,
        content={
            "code": 500,
            "message": "服务器内部错误",
            "detail": str(exc)
        }
    )


# ==================== 路由注册 ====================

# 注册 OCR 路由
from routers import ocr
app.include_router(ocr.router)


# ==================== 基础接口 ====================

@app.get(
    "/health",
    response_model=HealthResponse,
    summary="健康检查",
    description="检查服务是否正常运行"
)
async def health_check():
    """健康检查接口"""
    return HealthResponse(
        status="healthy",
        version="1.0.0",
        ocr_initialized=ocr_engine.is_initialized()
    )


@app.get(
    "/",
    summary="服务信息",
    description="获取服务基本信息"
)
async def root():
    """根路径接口"""
    return {
        "name": "zhpt-ocr-server",
        "version": "1.0.0",
        "description": "OCR 文档识别服务 - Python 实现",
        "docs_url": "/docs",
        "health_check": "/health"
    }


# ==================== 启动命令 ====================
if __name__ == "__main__":
    import uvicorn

    uvicorn.run(
        "api.main:app",
        host=settings.server_host,
        port=settings.server_port,
        reload=True,  # 开发模式: 自动重载
        log_level=settings.log_level.lower()
    )
