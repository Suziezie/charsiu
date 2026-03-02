import json
import logging
from typing import Dict, Optional

from app.config import settings

logger = logging.getLogger("charsiu.cache")


class MemoryCache:
    """
    内存缓存实现。
    生产环境应替换为 Redis，此处用 dict 便于开发调试。
    """

    def __init__(self):
        self._store: Dict[str, str] = {}

    async def get(self, key: str) -> Optional[str]:
        return self._store.get(key)

    async def set(self, key: str, value: str, ttl: Optional[int] = None):
        # 简单实现不支持 TTL，生产环境用 Redis
        self._store[key] = value

    async def delete(self, key: str):
        self._store.pop(key, None)

    async def exists(self, key: str) -> bool:
        return key in self._store


# 全局缓存实例
cache = MemoryCache()
