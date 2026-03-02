"""
RAG 纠错服务 —— ASR 识别后对文本进行方言纠错

数据来源:
- 粤语: wordshk (words.hk) / pycantonese / CanCLID/typo-corrector
- 台语: iCorpus 臺華平行新聞語料庫 / Taiwanese-Corpus / alznn dataset

工作原理:
1. 加载方言纠错词典 (JSON)
2. ASR 文本 → 分词 → 模糊匹配 → 纠正
3. 整句匹配 + 短语匹配 + 单词匹配 三级纠错
"""
import json
import logging
import re
from difflib import SequenceMatcher
from pathlib import Path
from typing import Dict, List, Optional, Tuple

from app.config import settings
from app.models.dialect import DialectType

logger = logging.getLogger("charsiu.rag")

DATA_DIR = Path(__file__).parent.parent / "data"


class CorrectionDict:
    """单个方言的纠错词典"""

    def __init__(self, dialect: DialectType):
        self.dialect = dialect
        self.corrections: Dict[str, str] = {}
        self.phrases: Dict[str, str] = {}
        self.whisper_fixes: Dict[str, str] = {}
        self._loaded = False

    def load(self):
        if self._loaded:
            return

        data_dir = Path(settings.rag_data_dir) if settings.rag_data_dir else DATA_DIR

        filename = {
            DialectType.CANTONESE: "cantonese_corrections.json",
            DialectType.TAIWANESE: "taiwanese_corrections.json",
        }.get(self.dialect)

        if not filename:
            logger.warning(f"方言 {self.dialect.value} 暂无纠错词典")
            self._loaded = True
            return

        filepath = data_dir / filename
        if not filepath.exists():
            logger.warning(f"纠错词典文件不存在: {filepath}")
            self._loaded = True
            return

        try:
            with open(filepath, "r", encoding="utf-8") as f:
                data = json.load(f)

            self.corrections = data.get("corrections", {})
            self.phrases = data.get("common_phrases", {})
            self.whisper_fixes = data.get("whisper_misrecognitions", {})

            total = len(self.corrections) + len(self.phrases) + len(self.whisper_fixes)
            logger.info(
                f"加载 {self.dialect.value} 纠错词典: "
                f"{len(self.corrections)} 词, {len(self.phrases)} 短语, "
                f"{len(self.whisper_fixes)} Whisper 修正, 共 {total} 条"
            )
        except Exception as e:
            logger.error(f"加载纠错词典失败: {e}")

        self._loaded = True


class RAGService:
    """RAG 纠错服务 —— ASR 后的文本校正"""

    def __init__(self):
        self._dicts: Dict[DialectType, CorrectionDict] = {}

    def _get_dict(self, dialect: DialectType) -> CorrectionDict:
        if dialect not in self._dicts:
            self._dicts[dialect] = CorrectionDict(dialect)
        d = self._dicts[dialect]
        d.load()
        return d

    async def correct(self, text: str, dialect: DialectType) -> str:
        """
        对 ASR 识别文本进行 RAG 纠错

        纠错优先级:
        1. Whisper 常见误识别修正 (精确匹配)
        2. 整句匹配 (如果整句在常用短语中)
        3. 短语级替换 (最长匹配优先)
        4. 词级替换

        返回纠错后的文本
        """
        if not settings.rag_enabled:
            return text

        if not text or not text.strip():
            return text

        cd = self._get_dict(dialect)
        original = text
        corrected = text

        # Step 1: Whisper 常见误识别修正 (最高优先级)
        for wrong, right in cd.whisper_fixes.items():
            if wrong in corrected:
                corrected = corrected.replace(wrong, right)

        # Step 2: 整句匹配
        stripped = corrected.strip()
        if stripped in cd.phrases:
            corrected = cd.phrases[stripped]
            logger.info(f"RAG 整句纠错 [{dialect.value}]: '{original}' → '{corrected}'")
            return corrected

        # Step 3: 短语级替换 (按长度降序，最长匹配优先)
        sorted_phrases = sorted(cd.phrases.keys(), key=len, reverse=True)
        for phrase in sorted_phrases:
            if phrase in corrected:
                corrected = corrected.replace(phrase, cd.phrases[phrase])

        # Step 4: 词级替换 (按长度降序)
        sorted_words = sorted(cd.corrections.keys(), key=len, reverse=True)
        for word in sorted_words:
            if word in corrected:
                corrected = corrected.replace(word, cd.corrections[word])

        if corrected != original:
            logger.info(f"RAG 纠错 [{dialect.value}]: '{original}' → '{corrected}'")

        return corrected

    async def fuzzy_correct(
        self, text: str, dialect: DialectType, threshold: float = 0.7
    ) -> str:
        """
        模糊纠错 —— 用于 ASR 置信度较低时的深度纠错

        使用编辑距离/序列匹配找到最相似的正确表达
        """
        cd = self._get_dict(dialect)

        # 先做精确纠错
        corrected = await self.correct(text, dialect)

        # 如果已经有变化，直接返回
        if corrected != text:
            return corrected

        # 对每个可能的子串尝试模糊匹配
        all_entries = {**cd.corrections, **cd.phrases, **cd.whisper_fixes}

        best_match = None
        best_score = 0.0
        best_key = ""

        for key, value in all_entries.items():
            score = SequenceMatcher(None, text, key).ratio()
            if score > best_score and score >= threshold:
                best_score = score
                best_match = value
                best_key = key

        if best_match:
            logger.info(
                f"RAG 模糊纠错 [{dialect.value}]: '{text}' → '{best_match}' "
                f"(匹配: '{best_key}', 相似度: {best_score:.2f})"
            )
            return best_match

        return corrected


# 全局服务实例
rag_service = RAGService()
