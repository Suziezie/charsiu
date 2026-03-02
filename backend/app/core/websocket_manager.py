import logging
from typing import Dict, Optional

from fastapi import WebSocket

from app.models.session import Session

logger = logging.getLogger("charsiu.ws_manager")


class WebSocketManager:
    """管理所有 WebSocket 连接和会话"""

    def __init__(self):
        # connection_id -> WebSocket
        self._connections: Dict[str, WebSocket] = {}
        # session_id -> Session
        self._sessions: Dict[str, Session] = {}
        # connection_id -> session_id
        self._conn_session_map: Dict[str, str] = {}

    async def connect(self, connection_id: str, websocket: WebSocket):
        await websocket.accept()
        self._connections[connection_id] = websocket
        logger.info(f"WebSocket 连接建立: {connection_id}")

    def disconnect(self, connection_id: str):
        self._connections.pop(connection_id, None)
        session_id = self._conn_session_map.pop(connection_id, None)
        if session_id:
            self._sessions.pop(session_id, None)
        logger.info(f"WebSocket 连接断开: {connection_id}")

    def create_session(self, connection_id: str, session_id: str) -> Session:
        session = Session(session_id=session_id)
        self._sessions[session_id] = session
        self._conn_session_map[connection_id] = session_id
        logger.info(f"会话创建: {session_id}")
        return session

    def get_session(self, session_id: str) -> Optional[Session]:
        return self._sessions.get(session_id)

    def get_websocket(self, connection_id: str) -> Optional[WebSocket]:
        return self._connections.get(connection_id)

    async def send_json(self, connection_id: str, data: dict):
        ws = self._connections.get(connection_id)
        if ws:
            await ws.send_json(data)

    @property
    def active_connections(self) -> int:
        return len(self._connections)


# 全局单例
ws_manager = WebSocketManager()
