import asyncio
import base64
import io
import logging
import os
import tempfile
from typing import Optional

import edge_tts

from app.models.dialect import DialectType, TTSProvider, get_dialect_config

logger = logging.getLogger("charsiu.tts")


class TTSResult:
    def __init__(self, audio_bytes: bytes, audio_format: str, duration_ms: int):
        self.audio_bytes = audio_bytes
        self.audio_format = audio_format
        self.duration_ms = duration_ms

    @property
    def audio_base64(self) -> str:
        return base64.b64encode(self.audio_bytes).decode("utf-8")


def _estimate_mp3_duration(audio_bytes: bytes) -> int:
    """粗略估算 MP3 时长（毫秒）"""
    if len(audio_bytes) < 100:
        return 0
    duration_ms = int(len(audio_bytes) / 6 * 1000 / 1000)
    return max(duration_ms, 500)


class TTSService:
    """语音合成服务 —— 按方言路由到不同 TTS 供应商"""

    async def synthesize(self, text: str, dialect: DialectType) -> TTSResult:
        """将文本合成为方言语音"""
        config = get_dialect_config(dialect)

        if config.tts_provider == TTSProvider.GPT_SOVITS:
            return await self._gpt_sovits_synthesize(text, dialect)

        # Edge TTS (粤语)
        return await self._edge_tts_synthesize(text, dialect)

    async def _edge_tts_synthesize(self, text: str, dialect: DialectType) -> TTSResult:
        """使用 Edge TTS 合成粤语语音"""
        config = get_dialect_config(dialect)
        voice = config.tts_config.get("voice", "zh-HK-HiuGaaiNeural")

        # 检查文本是否为空
        if not text or not text.strip():
            logger.warning(f"TTS 文本为空，返回静音")
            return self._silence_fallback("无内容")

        try:
            with tempfile.NamedTemporaryFile(suffix=".mp3", delete=False) as tmp:
                mp3_path = tmp.name

            logger.info(f"Edge TTS 开始合成: text='{text[:30]}...', voice={voice}")
            communicate = edge_tts.Communicate(text, voice=voice)
            await communicate.save(mp3_path)

            # 读取 MP3 数据
            with open(mp3_path, "rb") as f:
                mp3_bytes = f.read()
            
            os.unlink(mp3_path)
            
            if len(mp3_bytes) < 100:
                logger.warning(f"Edge TTS 返回音频过小 ({len(mp3_bytes)} bytes)，返回静音")
                return self._silence_fallback(text)
            
            duration_ms = _estimate_mp3_duration(mp3_bytes)

            logger.info(f"Edge TTS 合成完成 [{dialect.value}]: voice={voice}, {len(mp3_bytes)} bytes, {duration_ms}ms")

            # 转换为 WAV 格式以确保浏览器兼容性
            wav_bytes = self._mp3_to_wav(mp3_bytes)

            return TTSResult(
                audio_bytes=wav_bytes,
                audio_format="wav",
                duration_ms=duration_ms,
            )

        except Exception as e:
            logger.error(f"Edge TTS 合成失败: {e}")
            # 尝试使用本地 TTS 或返回更明显的错误提示
            return await self._local_tts_fallback(text, dialect)

    def _mp3_to_wav(self, mp3_bytes: bytes) -> bytes:
        """将 MP3 转换为 WAV 格式"""
        try:
            # 尝试使用 pydub
            from pydub import AudioSegment
            import io
            
            audio = AudioSegment.from_mp3(io.BytesIO(mp3_bytes))
            audio = audio.set_frame_rate(16000).set_channels(1).set_sample_width(2)
            
            wav_buffer = io.BytesIO()
            audio.export(wav_buffer, format="wav")
            return wav_buffer.getvalue()
        except Exception as e:
            logger.warning(f"MP3 转 WAV 失败: {e}，返回原始 MP3")
            return mp3_bytes

    async def _local_tts_fallback(self, text: str, dialect: DialectType) -> TTSResult:
        """
        本地 TTS 降级方案 - 使用 pyttsx3 或其他本地 TTS 引擎
        """
        try:
            import pyttsx3
            import tempfile
            import os
            
            engine = pyttsx3.init()
            engine.setProperty('rate', 150)
            
            # 创建临时 WAV 文件
            with tempfile.NamedTemporaryFile(suffix='.wav', delete=False) as tmp:
                wav_path = tmp.name
            
            engine.save_to_file(text, wav_path)
            engine.runAndWait()
            
            with open(wav_path, 'rb') as f:
                wav_bytes = f.read()
            os.unlink(wav_path)
            
            duration_ms = len(text) * 200  # 粗略估算
            
            logger.info(f"本地 TTS 合成完成: {len(wav_bytes)} bytes")
            return TTSResult(
                audio_bytes=wav_bytes,
                audio_format="wav",
                duration_ms=duration_ms,
            )
        except Exception as e:
            logger.warning(f"本地 TTS 也失败了: {e}，返回静音")
            return self._silence_fallback(text)

    async def _gpt_sovits_synthesize(self, text: str, dialect: DialectType) -> TTSResult:
        """
        GPT-SoVITS 台语语音合成 (预留)。
        当前返回静音占位，待用户提供训练音频后接入真实模型。
        """
        logger.info(f"GPT-SoVITS 台语 TTS 尚未接入，返回静音占位: {text[:30]}...")
        return await self._local_tts_fallback(text, dialect)

    def _silence_fallback(self, text: str) -> TTSResult:
        """生成静音音频作为降级方案"""
        import struct
        import wave
        import io

        duration_ms = len(text) * 150
        sample_rate = 16000
        num_samples = int(sample_rate * duration_ms / 1000)

        buffer = io.BytesIO()
        with wave.open(buffer, 'wb') as wav:
            wav.setnchannels(1)
            wav.setsampwidth(2)
            wav.setframerate(sample_rate)
            silence = struct.pack('<' + 'h' * num_samples, *([0] * num_samples))
            wav.writeframes(silence)

        return TTSResult(
            audio_bytes=buffer.getvalue(),
            audio_format="wav",
            duration_ms=duration_ms,
        )


# 全局服务实例
tts_service = TTSService()
