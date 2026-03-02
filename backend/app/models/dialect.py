from enum import Enum
from typing import Dict

from pydantic import BaseModel


class DialectType(str, Enum):
    CANTONESE = "cantonese"     # 粤语
    TAIWANESE = "taiwanese"     # 台语


class STTProvider(str, Enum):
    WHISPER = "whisper"                 # 本地 Whisper 模型 (粤语)
    TAIWANESE_ASR = "taiwanese_asr"     # Taiwan-Tongues ASR (台语)


class TTSProvider(str, Enum):
    EDGE_TTS = "edge_tts"       # 微软 Edge TTS (粤语)
    FISH_SPEECH = "fish_speech"  # Fish Speech (台语)
    GPT_SOVITS = "gpt_sovits"   # GPT-SoVITS (预留)


class DialectConfig(BaseModel):
    """单个方言的完整配置"""
    type: DialectType
    display_name: str
    stt_provider: STTProvider
    tts_provider: TTSProvider
    stt_config: dict = {}       # 供应商特定 STT 配置
    tts_config: dict = {}       # 供应商特定 TTS 配置
    prompt_file: str            # LLM 系统提示词文件名


DIALECT_CONFIGS: Dict[DialectType, DialectConfig] = {
    DialectType.CANTONESE: DialectConfig(
        type=DialectType.CANTONESE,
        display_name="粵語",
        stt_provider=STTProvider.WHISPER,
        stt_config={"language": "zh"},
        tts_provider=TTSProvider.EDGE_TTS,
        tts_config={"voice": "zh-HK-HiuGaaiNeural"},
        prompt_file="cantonese.txt",
    ),
    DialectType.TAIWANESE: DialectConfig(
        type=DialectType.TAIWANESE,
        display_name="台語",
        stt_provider=STTProvider.WHISPER,
        stt_config={"language": "zh"},
        tts_provider=TTSProvider.FISH_SPEECH,
        tts_config={"voice": "zh-TW-YunJheNeural"},  # Edge TTS 降级用
        prompt_file="taiwanese.txt",
    ),
}


class DialectDetectionResult(BaseModel):
    """方言检测结果"""
    dialect: DialectType
    confidence: float
    text: str  # 识别出的文本


def get_dialect_config(dialect: DialectType) -> DialectConfig:
    return DIALECT_CONFIGS[dialect]
