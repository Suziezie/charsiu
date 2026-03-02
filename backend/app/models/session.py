import time
from typing import List, Optional

from pydantic import BaseModel, Field

from app.models.dialect import DialectType


class Message(BaseModel):
    role: str               # "user" | "assistant"
    content: str
    timestamp: float = Field(default_factory=time.time)


class Session(BaseModel):
    session_id: str
    detected_dialect: Optional[DialectType] = None
    manual_dialect: Optional[DialectType] = None   # 用户手动选择的方言
    conversation_history: List[Message] = []
    audio_buffer: List[str] = []                   # base64 音频块缓冲
    created_at: float = Field(default_factory=time.time)
    last_active: float = Field(default_factory=time.time)

    @property
    def active_dialect(self) -> DialectType:
        """获取当前生效的方言: 手动选择 > 自动检测 > 粤语兜底"""
        if self.manual_dialect:
            return self.manual_dialect
        if self.detected_dialect:
            return self.detected_dialect
        return DialectType.CANTONESE

    def add_user_message(self, content: str):
        self.conversation_history.append(Message(role="user", content=content))
        self.last_active = time.time()

    def add_assistant_message(self, content: str):
        self.conversation_history.append(Message(role="assistant", content=content))
        self.last_active = time.time()

    def get_recent_history(self, limit: int = 10) -> List[Message]:
        return self.conversation_history[-limit:]

    def clear_audio_buffer(self):
        self.audio_buffer = []
