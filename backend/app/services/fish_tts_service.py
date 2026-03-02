"""
Fish Speech TTS 服务 —— 台语语音合成

使用 Fish Audio API 进行文本到语音合成。
支持:
- 多语言 TTS (中文、闽南语等)
- 自定义参考音色
- 音频格式转换

API 文档: https://docs.fish.audio
"""
import base64
import io
import logging
from typing import Optional

import httpx

from app.config import settings

logger = logging.getLogger("charsiu.fish_tts")


class FishTTSResult:
    """Fish Speech 合成结果"""

    def __init__(self, audio_bytes: bytes, audio_format: str, duration_ms: int):
        self.audio_bytes = audio_bytes
        self.audio_format = audio_format
        self.duration_ms = duration_ms

    @property
    def audio_base64(self) -> str:
        return base64.b64encode(self.audio_bytes).decode("utf-8")


class FishTTSService:
    """Fish Speech TTS 服务"""

    def __init__(self):
        self.api_url = settings.fish_speech_api_url
        self.api_key = settings.fish_speech_api_key
        self.reference_id = settings.fish_speech_reference_id
        self.version = settings.fish_speech_version

    async def synthesize(
        self,
        text: str,
        reference_id: Optional[str] = None,
        speed: float = 1.0,
    ) -> Optional[FishTTSResult]:
        """
        使用 Fish Speech API 合成语音

        Args:
            text: 要合成的文本
            reference_id: 参考音色 ID (覆盖默认)
            speed: 语速 (0.5-2.0)

        Returns:
            FishTTSResult 或 None (失败时)
        """
        if not text or not text.strip():
            logger.warning("Fish TTS 文本为空")
            return None

        if not self.api_key:
            logger.warning("Fish Speech API Key 未配置 (FISH_SPEECH_KEY)")
            return None

        ref_id = reference_id or self.reference_id
        if not ref_id:
            logger.warning(
                "Fish Speech reference_id 未配置。"
                "请在 Fish Audio 平台上传参考音频获取 reference_id，"
                "或设置 FISH_SPEECH_REFERENCE_ID 环境变量。"
            )
            return None

        try:
            tts_url = f"{self.api_url}/v1/tts"

            request_body = {
                "text": text,
                "reference_id": ref_id,
                "speed": speed,
                "format": "mp3",
            }

            logger.info(f"Fish TTS 请求: text='{text[:30]}...', ref={ref_id}")

            async with httpx.AsyncClient(timeout=30) as client:
                response = await client.post(
                    tts_url,
                    headers={
                        "Authorization": f"Bearer {self.api_key}",
                        "Content-Type": "application/json",
                    },
                    json=request_body,
                )
                response.raise_for_status()

                content_type = response.headers.get("content-type", "")

                if "audio" in content_type:
                    # 直接返回音频流
                    audio_bytes = response.content
                elif "json" in content_type:
                    # JSON 响应 (可能包含 URL 或错误)
                    data = response.json()
                    if "error" in data:
                        logger.error(f"Fish TTS API 错误: {data['error']}")
                        return None
                    # 如果返回了 URL, 下载音频
                    audio_url = data.get("audio_url", data.get("url", ""))
                    if audio_url:
                        audio_resp = await client.get(audio_url)
                        audio_bytes = audio_resp.content
                    else:
                        logger.error(f"Fish TTS 返回格式异常: {data}")
                        return None
                else:
                    audio_bytes = response.content

            if len(audio_bytes) < 100:
                logger.warning(f"Fish TTS 返回音频过小: {len(audio_bytes)} bytes")
                return None

            # 转换为 WAV 确保浏览器兼容
            wav_bytes = self._mp3_to_wav(audio_bytes)
            duration_ms = self._estimate_duration(audio_bytes)

            logger.info(
                f"Fish TTS 合成完成: {len(wav_bytes)} bytes, {duration_ms}ms"
            )

            return FishTTSResult(
                audio_bytes=wav_bytes,
                audio_format="wav",
                duration_ms=duration_ms,
            )

        except httpx.HTTPStatusError as e:
            logger.error(f"Fish TTS HTTP 错误 {e.response.status_code}: {e}")
            return None
        except Exception as e:
            logger.error(f"Fish TTS 合成失败: {e}")
            return None

    def _mp3_to_wav(self, mp3_bytes: bytes) -> bytes:
        """MP3 → WAV 转换"""
        try:
            from pydub import AudioSegment

            audio = AudioSegment.from_mp3(io.BytesIO(mp3_bytes))
            audio = audio.set_frame_rate(16000).set_channels(1).set_sample_width(2)

            wav_buffer = io.BytesIO()
            audio.export(wav_buffer, format="wav")
            return wav_buffer.getvalue()
        except Exception as e:
            logger.warning(f"MP3 → WAV 转换失败: {e}，返回原始 MP3")
            return mp3_bytes

    def _estimate_duration(self, audio_bytes: bytes) -> int:
        """估算音频时长 (ms)"""
        return max(int(len(audio_bytes) / 6 * 1000 / 1000), 500)


# 全局服务实例
fish_tts_service = FishTTSService()
