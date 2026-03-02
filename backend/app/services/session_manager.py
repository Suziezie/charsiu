import logging
import time
from typing import Dict, List, Optional

from app.config import settings
from app.models.dialect import DialectType
from app.models.session import Message, Session

logger = logging.getLogger("charsiu.session")


class SessionManager:
    """
    会话管理服务。
    MVP 使用内存存储，生产环境替换为 Redis。
    """

    def __init__(self):
        self._sessions: Dict[str, Session] = {}

    def create_session(self, session_id: str) -> Session:
        session = Session(session_id=session_id)
        self._sessions[session_id] = session
        logger.info(f"创建会话: {session_id}")
        return session

    def get_session(self, session_id: str) -> Optional[Session]:
        session = self._sessions.get(session_id)
        if session:
            # 检查是否过期
            if time.time() - session.last_active > settings.session_ttl_seconds:
                self._sessions.pop(session_id, None)
                logger.info(f"会话过期已清理: {session_id}")
                return None
        return session

    def get_or_create_session(self, session_id: str) -> Session:
        session = self.get_session(session_id)
        if not session:
            session = self.create_session(session_id)
        return session

    def update_dialect(self, session_id: str, dialect: DialectType):
        session = self.get_session(session_id)
        if session:
            session.detected_dialect = dialect
            session.last_active = time.time()

    def add_turn(self, session_id: str, user_msg: str, assistant_msg: str):
        session = self.get_session(session_id)
        if session:
            session.add_user_message(user_msg)
            session.add_assistant_message(assistant_msg)

    def get_history(self, session_id: str, limit: int = 10) -> List[Message]:
        session = self.get_session(session_id)
        if session:
            return session.get_recent_history(limit)
        return []

    def delete_session(self, session_id: str):
        self._sessions.pop(session_id, None)

    def cleanup_expired(self):
        """清理过期会话"""
        now = time.time()
        expired = [
            sid
            for sid, s in self._sessions.items()
            if now - s.last_active > settings.session_ttl_seconds
        ]
        for sid in expired:
            self._sessions.pop(sid, None)
        if expired:
            logger.info(f"清理 {len(expired)} 个过期会话")


# 全局实例
session_manager = SessionManager()
