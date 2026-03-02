import asyncio
import json
import logging
from typing import Optional

import websockets

from app.config import settings
from app.models.dialect import DialectDetectionResult, DialectType

logger = logging.getLogger("charsiu.taiwanese_asr")


class TaiwaneseASRService:
    """
    台语语音识别服务。
    连接 Taiwan-Tongues-ASR-CE 的 WebSocket API。
    参考: https://github.com/adi-gov-tw/Taiwan-Tongues-ASR-CE
    """

    def __init__(self):
        self.api_url = settings.taiwanese_asr_api_url

    async def recognize(self, audio_bytes: bytes) -> DialectDetectionResult:
        """识别台语音频"""
        if not self.api_url:
            logger.warning("台语 ASR API URL 未配置，使用模拟识别")
            return self._mock_recognize()

        try:
            return await self._api_recognize(audio_bytes)
        except Exception as e:
            logger.error(f"台语 ASR API 调用失败: {e}，降级为模拟识别")
            return self._mock_recognize()

    async def _api_recognize(self, audio_bytes: bytes) -> DialectDetectionResult:
        """
        通过 WebSocket API 调用 Taiwan-Tongues-ASR-CE 服务。
        端点: ws://{host}:5000/ws/v1/transcript
        输入: Int16 PCM 16kHz 音频块
        """
        recognized_text = ""

        async with websockets.connect(
            self.api_url,
            ping_interval=None,
            close_timeout=10,
        ) as ws:
            logger.info(f"连接台语 ASR API: {self.api_url}")

            # 分块发送音频数据 (每块 3200 bytes = 100ms of 16kHz 16-bit mono)
            chunk_size = 3200
            for i in range(0, len(audio_bytes), chunk_size):
                chunk = audio_bytes[i : i + chunk_size]
                await ws.send(chunk)
                await asyncio.sleep(0.05)  # 模拟实时流

            # 发送空数据表示音频结束
            await ws.send(b"")

            # 接收识别结果
            try:
                while True:
                    result = await asyncio.wait_for(ws.recv(), timeout=15)
                    if isinstance(result, str):
                        data = json.loads(result)
                        # Taiwan-Tongues 返回格式可能包含 text 字段
                        text = data.get("text", data.get("transcript", ""))
                        if text:
                            recognized_text = text
                        # 检查是否为最终结果
                        if data.get("is_final", data.get("final", False)):
                            break
                    else:
                        # 二进制数据，跳过
                        continue
            except asyncio.TimeoutError:
                logger.info("台语 ASR 接收超时，使用已收到的结果")

        logger.info(f"台语 ASR 识别结果: {recognized_text}")

        return DialectDetectionResult(
            dialect=DialectType.TAIWANESE,
            confidence=0.85,
            text=recognized_text.strip(),
        )

    def _mock_recognize(self) -> DialectDetectionResult:
        """模拟台语识别 (API 不可用时的降级)"""
        return DialectDetectionResult(
            dialect=DialectType.TAIWANESE,
            confidence=0.90,
            text="你好，今仔日天氣真好！",
        )


# 全局服务实例
taiwanese_asr_service = TaiwaneseASRService()
