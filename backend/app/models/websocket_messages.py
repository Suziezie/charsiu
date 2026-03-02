from enum import Enum
from typing import Optional

from pydantic import BaseModel


# ==================== 客户端 → 服务器 ====================

class ClientMessageType(str, Enum):
    START_RECORDING = "start_recording"
    AUDIO_CHUNK = "audio_chunk"
    STOP_RECORDING = "stop_recording"
    CANCEL = "cancel"
    SET_DIALECT = "set_dialect"      # 手动设置方言


class StartRecordingMessage(BaseModel):
    type: str = ClientMessageType.START_RECORDING
    session_id: str
    timestamp: int


class AudioChunkMessage(BaseModel):
    type: str = ClientMessageType.AUDIO_CHUNK
    session_id: str
    sequence: int
    audio_data: str  # base64 编码的 PCM 数据
    format: str = "pcm_16khz_16bit_mono"


class StopRecordingMessage(BaseModel):
    type: str = ClientMessageType.STOP_RECORDING
    session_id: str
    timestamp: int


class CancelMessage(BaseModel):
    type: str = ClientMessageType.CANCEL
    session_id: str


class SetDialectMessage(BaseModel):
    type: str = ClientMessageType.SET_DIALECT
    session_id: str
    dialect: str


# ==================== 服务器 → 客户端 ====================

class ServerMessageType(str, Enum):
    RECORDING_STARTED = "recording_started"
    TRANSCRIPTION_PROGRESS = "transcription_progress"
    TRANSCRIPTION_COMPLETE = "transcription_complete"
    LLM_RESPONSE = "llm_response"
    LLM_CHUNK = "llm_chunk"          # 流式 LLM 文本块
    AUDIO_RESPONSE = "audio_response"
    GREETING = "greeting"             # 开场白
    ERROR = "error"


class RecordingStartedMessage(BaseModel):
    type: str = ServerMessageType.RECORDING_STARTED
    session_id: str
    status: str = "ready"


class TranscriptionProgressMessage(BaseModel):
    type: str = ServerMessageType.TRANSCRIPTION_PROGRESS
    session_id: str
    partial_text: str


class TranscriptionCompleteMessage(BaseModel):
    type: str = ServerMessageType.TRANSCRIPTION_COMPLETE
    session_id: str
    text: str
    dialect: str
    confidence: float


class LLMResponseMessage(BaseModel):
    type: str = ServerMessageType.LLM_RESPONSE
    session_id: str
    text: str
    dialect: str


class AudioResponseMessage(BaseModel):
    type: str = ServerMessageType.AUDIO_RESPONSE
    session_id: str
    audio_data: str       # base64 编码的音频数据
    audio_format: str     # mp3 / wav
    duration_ms: int
    text: str             # 回答文本 (用于展示)


class LLMChunkMessage(BaseModel):
    """流式 LLM 文本块"""
    type: str = ServerMessageType.LLM_CHUNK
    session_id: str
    chunk: str            # 本次增量文本
    done: bool = False    # 是否完成


class GreetingMessage(BaseModel):
    """开场白消息"""
    type: str = ServerMessageType.GREETING
    session_id: str
    text: str
    dialect: str
    audio_data: Optional[str] = None
    audio_format: Optional[str] = None
    duration_ms: Optional[int] = None


class ErrorMessage(BaseModel):
    type: str = ServerMessageType.ERROR
    session_id: Optional[str] = None
    error_code: str
    message: str
