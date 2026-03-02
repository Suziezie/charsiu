import logging
import os
import subprocess

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse

from app.api.health import router as health_router
from app.api.websocket import router as ws_router
from app.config import settings

logger = logging.getLogger("charsiu")


def _setup_logging():
    """
    配置 charsiu 命名空间日志。
    必须在 startup 事件中调用，否则会被 uvicorn 的 dictConfig 覆盖。
    """
    log_level = logging.DEBUG if settings.debug else logging.INFO
    charsiu_logger = logging.getLogger("charsiu")
    charsiu_logger.setLevel(log_level)

    if not charsiu_logger.handlers:
        fmt = logging.Formatter("%(asctime)s [%(levelname)s] %(name)s: %(message)s")

        stream_handler = logging.StreamHandler()
        stream_handler.setLevel(log_level)
        stream_handler.setFormatter(fmt)
        charsiu_logger.addHandler(stream_handler)

        import tempfile
        log_dir = tempfile.gettempdir()
        file_handler = logging.FileHandler(os.path.join(log_dir, "charsiu_app.log"), mode="w")
        file_handler.setLevel(log_level)
        file_handler.setFormatter(fmt)
        charsiu_logger.addHandler(file_handler)


def create_app() -> FastAPI:
    app = FastAPI(
        title="叉烧 Char Siu",
        description="方言语音助手后端服务",
        version="0.1.0",
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    app.include_router(health_router)
    app.include_router(ws_router)

    # 静态文件目录路径 (魔搭创空间部署时前端构建到此目录)
    static_dir = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(__file__))), "web", "dist")
    
    # 根路径返回前端首页
    @app.get("/")
    async def root():
        index_path = os.path.join(static_dir, "index.html")
        if os.path.exists(index_path):
            return FileResponse(index_path)
        # 如果前端未构建，返回 API 信息
        return {"message": "叉烧 Char Siu API", "docs": "/docs", "health": "/health"}

    # 处理静态资源和 SPA 路由回退
    @app.get("/{path:path}")
    async def serve_static(path: str):
        # 排除 API 路由
        if path.startswith("ws") or path == "health" or path == "docs" or path == "openapi.json":
            return {"detail": "Not Found"}
        file_path = os.path.join(static_dir, path)
        if os.path.exists(file_path) and os.path.isfile(file_path):
            return FileResponse(file_path)
        # SPA 路由回退到 index.html
        index_path = os.path.join(static_dir, "index.html")
        if os.path.exists(index_path):
            return FileResponse(index_path)
        return {"detail": "Not Found"}

    @app.on_event("startup")
    async def startup():
        _setup_logging()
        
        # 验证FFmpeg是否可用 (魔搭环境已预装)
        try:
            result = subprocess.run(['ffmpeg', '-version'], capture_output=True, text=True, timeout=5, encoding='utf-8')
            if result.returncode == 0:
                logger.info("FFmpeg 配置成功")
            else:
                logger.warning("FFmpeg 可能不可用")
        except FileNotFoundError:
            # 尝试使用 imageio-ffmpeg 提供的 FFmpeg 二进制
            try:
                import imageio_ffmpeg
                ffmpeg_path = imageio_ffmpeg.get_ffmpeg_exe()
                ffmpeg_dir = os.path.dirname(ffmpeg_path)
                os.environ["PATH"] = ffmpeg_dir + os.pathsep + os.environ.get("PATH", "")
                logger.info(f"使用 imageio-ffmpeg 提供的 FFmpeg: {ffmpeg_path}")
            except ImportError:
                logger.warning("FFmpeg 未找到，请确保已正确安装并配置路径")
        except Exception as e:
            logger.warning(f"FFmpeg 验证失败: {e}")
        
        os.makedirs(settings.audio_storage_dir, exist_ok=True)
        logger.info("叉烧后端服务启动完成")
        logger.info(f"前端静态文件目录: {static_dir}, 存在: {os.path.exists(static_dir)}")

    return app


app = create_app()
