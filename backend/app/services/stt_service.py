import io
import logging
import tempfile
import wave
from typing import Optional

import numpy as np
import whisper

from app.config import settings
from app.models.dialect import (
    DialectDetectionResult,
    DialectType,
    STTProvider,
    get_dialect_config,
)
from app.services.taiwanese_asr_service import taiwanese_asr_service

logger = logging.getLogger("charsiu.stt")


class STTService:
    """语音识别服务 —— 按方言路由到不同 STT 供应商，并集成 RAG 纠错"""

    def __init__(self):
        self._whisper_model = None

    def _get_whisper_model(self):
        """懒加载 Whisper 模型"""
        if self._whisper_model is None:
            model_name = settings.whisper_model
            logger.info(f"加载 Whisper 模型: {model_name}")
            self._whisper_model = whisper.load_model(model_name)
            logger.info(f"Whisper 模型 {model_name} 加载完成")
        return self._whisper_model

    async def recognize(
        self,
        audio_bytes: bytes,
        dialect: Optional[DialectType] = None,
    ) -> DialectDetectionResult:
        """
        识别音频内容:
        1. 按方言路由到对应 STT 供应商
        2. ASR 完成后通过 RAG 纠错
        """
        target_dialect = dialect or DialectType.CANTONESE
        config = get_dialect_config(target_dialect)

        if config.stt_provider == STTProvider.TAIWANESE_ASR:
            result = await taiwanese_asr_service.recognize(audio_bytes)
        else:
            result = await self._whisper_recognize(audio_bytes, target_dialect)

        # RAG 纠错
        corrected_text = await self._rag_correct(result.text, result.dialect)
        if corrected_text != result.text:
            logger.info(
                f"RAG 纠错: '{result.text}' → '{corrected_text}'"
            )
            result = DialectDetectionResult(
                dialect=result.dialect,
                confidence=result.confidence,
                text=corrected_text,
            )

        return result

    async def _rag_correct(self, text: str, dialect: DialectType) -> str:
        """调用 RAG 服务进行纠错"""
        try:
            from app.services.rag_service import rag_service
            return await rag_service.correct(text, dialect)
        except Exception as e:
            logger.warning(f"RAG 纠错失败: {e}，返回原始文本")
            return text

    async def _whisper_recognize(
        self,
        audio_bytes: bytes,
        dialect: DialectType,
    ) -> DialectDetectionResult:
        """使用本地 Whisper 模型识别语音"""
        import asyncio

        config = get_dialect_config(dialect)
        language = config.stt_config.get("language", "zh")

        logger.info(f"开始 Whisper 识别: {len(audio_bytes)} bytes, language={language}")

        wav_path = self._pcm_to_wav_file(audio_bytes)

        try:
            loop = asyncio.get_event_loop()
            result = await loop.run_in_executor(
                None,
                self._run_whisper,
                wav_path,
                language,
            )

            text = result.get("text", "").strip()
            logger.info(f"Whisper 识别结果 [{dialect.value}]: {text}")

            return DialectDetectionResult(
                dialect=dialect,
                confidence=0.85,
                text=text,
            )

        finally:
            import os
            if os.path.exists(wav_path):
                os.unlink(wav_path)

    def _run_whisper(self, audio_path: str, language: str) -> dict:
        """运行 Whisper 转录（同步）"""
        model = self._get_whisper_model()
        result = model.transcribe(
            audio_path,
            language=language,
            fp16=False,
        )
        return result

    def _pcm_to_wav_file(
        self,
        pcm_bytes: bytes,
        sample_rate: int = 16000,
        sample_width: int = 2,
        channels: int = 1,
    ) -> str:
        """将 PCM 字节转换为临时 WAV 文件"""
        with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as tmp:
            wav_path = tmp.name

        with wave.open(wav_path, "wb") as wav:
            wav.setnchannels(channels)
            wav.setsampwidth(sample_width)
            wav.setframerate(sample_rate)
            wav.writeframes(pcm_bytes)

        return wav_path


# 全局服务实例
stt_service = STTService()
