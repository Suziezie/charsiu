from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    # 服务配置 (魔搭创空间要求)
    app_host: str = "0.0.0.0"
    app_port: int = 7860
    debug: bool = True

    # Redis
    redis_url: str = "redis://localhost:6379/0"

    # 台语 ASR (Taiwan-Tongues-ASR-CE)
    taiwanese_asr_api_url: str = "ws://localhost:5000/ws/v1/transcript"

    # Whisper 本地语音识别 (粤语 STT)
    # 模型大小: tiny, base, small, medium, large (越大越准但越慢)
    whisper_model: str = "small"

    # 魔搭 ModelScope API-Inference (LLM) - 从环境变量加载 (xxx_KEY 格式)
    modelscope_api_key: str = ""  # 优先从 MODELSCOPE_KEY 环境变量读取
    modelscope_base_url: str = "https://api-inference.modelscope.cn/v1"
    modelscope_model: str = "Qwen/Qwen3-8B"

    # 音频存储
    audio_storage_dir: str = "./audio_cache"

    # 会话配置
    session_ttl_seconds: int = 1800  # 30 分钟

    model_config = {"env_file": ".env", "env_file_encoding": "utf-8", "extra": "ignore"}

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        # 从环境变量加载 API Key (魔搭创空间要求 xxx_KEY 格式)
        import os
        if not self.modelscope_api_key:
            self.modelscope_api_key = os.getenv("MODELSCOPE_KEY", "")


settings = Settings()
