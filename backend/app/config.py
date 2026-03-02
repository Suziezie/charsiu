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
    whisper_model: str = "small"

    # 魔搭 ModelScope API-Inference (LLM) - 从环境变量加载
    modelscope_api_key: str = ""
    modelscope_base_url: str = "https://api-inference.modelscope.cn/v1"
    modelscope_model: str = "Qwen/Qwen3-8B"

    # Agent 模型 (支持 function calling 的模型)
    agent_model: str = "Qwen/Qwen3-8B"
    agent_enable_thinking: bool = True

    # Fish Speech TTS 配置
    fish_speech_api_url: str = "https://api.fish.audio"
    fish_speech_api_key: str = ""
    fish_speech_reference_id: str = ""  # 台语参考音色 ID
    fish_speech_version: str = "v1"

    # RAG 纠错配置
    rag_enabled: bool = True
    rag_data_dir: str = ""  # 留空则使用默认 app/data 目录

    # 天气 API (免费接口)
    weather_api_key: str = ""  # 和风天气 API Key
    weather_api_url: str = "https://devapi.qweather.com/v7"

    # 音频存储
    audio_storage_dir: str = "./audio_cache"

    # 会话配置
    session_ttl_seconds: int = 1800  # 30 分钟

    model_config = {"env_file": ".env", "env_file_encoding": "utf-8", "extra": "ignore"}

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        import os
        if not self.modelscope_api_key:
            self.modelscope_api_key = os.getenv("MODELSCOPE_KEY", "")
        if not self.fish_speech_api_key:
            self.fish_speech_api_key = os.getenv("FISH_SPEECH_KEY", "")
        if not self.weather_api_key:
            self.weather_api_key = os.getenv("WEATHER_API_KEY", "")


settings = Settings()
