import logging

from app.models.dialect import DialectType

logger = logging.getLogger("charsiu.dialect_detector")


class DialectDetector:
    """
    方言检测。

    当前策略：用户手动选择方言（粤语 / 台语）。
    """

    def fallback_dialect(self) -> DialectType:
        """兜底方言"""
        return DialectType.CANTONESE


dialect_detector = DialectDetector()
