import logging
import uuid

from fastapi import APIRouter, WebSocket, WebSocketDisconnect

from app.core.audio_processor import decode_audio_chunks, encode_audio
from app.core.websocket_manager import ws_manager
from app.models.dialect import DialectType
from app.models.websocket_messages import (
    AudioResponseMessage,
    ErrorMessage,
    LLMResponseMessage,
    RecordingStartedMessage,
    TranscriptionCompleteMessage,
)
from app.services.llm_service import llm_service
from app.services.session_manager import session_manager
from app.services.stt_service import stt_service
from app.services.tts_service import tts_service

logger = logging.getLogger("charsiu.ws")

router = APIRouter()


@router.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket):
    connection_id = str(uuid.uuid4())
    await ws_manager.connect(connection_id, websocket)

    try:
        while True:
            data = await websocket.receive_json()
            msg_type = data.get("type")

            if msg_type == "start_recording":
                await _handle_start_recording(connection_id, data)

            elif msg_type == "audio_chunk":
                await _handle_audio_chunk(data)

            elif msg_type == "stop_recording":
                await _handle_stop_recording(connection_id, data)

            elif msg_type == "cancel":
                await _handle_cancel(data)

            elif msg_type == "set_dialect":
                await _handle_set_dialect(data)

            else:
                logger.warning(f"未知消息类型: {msg_type}")

    except WebSocketDisconnect:
        logger.info(f"客户端断开连接: {connection_id}")
    except Exception as e:
        logger.exception(f"WebSocket 处理异常: {e}")
        try:
            await websocket.send_json(
                ErrorMessage(
                    error_code="INTERNAL_ERROR",
                    message=str(e),
                ).model_dump()
            )
        except Exception:
            pass
    finally:
        ws_manager.disconnect(connection_id)


async def _handle_start_recording(connection_id: str, data: dict):
    """处理开始录音"""
    session_id = data.get("session_id", str(uuid.uuid4()))
    session = session_manager.get_or_create_session(session_id)
    session.clear_audio_buffer()

    # 同时在 ws_manager 中记录连接与会话的映射
    ws_manager._conn_session_map[connection_id] = session_id
    ws_manager._sessions[session_id] = session

    await ws_manager.send_json(
        connection_id,
        RecordingStartedMessage(session_id=session_id).model_dump(),
    )
    logger.info(f"开始录音: session={session_id}")


async def _handle_audio_chunk(data: dict):
    """处理音频数据块"""
    session_id = data.get("session_id")
    audio_data = data.get("audio_data", "")

    session = session_manager.get_session(session_id)
    if session and audio_data:
        session.audio_buffer.append(audio_data)


async def _handle_stop_recording(connection_id: str, data: dict):
    """
    处理停止录音 —— 核心编排逻辑:
    1. 合并音频 → 2. STT 识别 → 3. LLM 生成回答 → 4. TTS 合成语音
    """
    session_id = data.get("session_id")
    session = session_manager.get_session(session_id)

    if not session:
        await ws_manager.send_json(
            connection_id,
            ErrorMessage(
                session_id=session_id,
                error_code="SESSION_NOT_FOUND",
                message="会话不存在，请重新开始",
            ).model_dump(),
        )
        return

    try:
        # Step 1: 合并音频缓冲
        audio_bytes = decode_audio_chunks(session.audio_buffer)
        session.clear_audio_buffer()

        if len(audio_bytes) < 3200:  # 太短 (< 100ms)
            await ws_manager.send_json(
                connection_id,
                ErrorMessage(
                    session_id=session_id,
                    error_code="AUDIO_TOO_SHORT",
                    message="录音太短了，请重试",
                ).model_dump(),
            )
            return

        # Step 2: STT 语音识别
        logger.info(f"开始 STT 识别: {len(audio_bytes)} bytes")
        stt_result = await stt_service.recognize(audio_bytes, session.active_dialect)

        # 更新方言检测结果
        session_manager.update_dialect(session_id, stt_result.dialect)

        await ws_manager.send_json(
            connection_id,
            TranscriptionCompleteMessage(
                session_id=session_id,
                text=stt_result.text,
                dialect=stt_result.dialect.value,
                confidence=stt_result.confidence,
            ).model_dump(),
        )

        # Step 3: LLM 生成方言回答
        logger.info(f"开始 LLM 生成: dialect={stt_result.dialect.value}")
        history = session_manager.get_history(session_id)
        llm_response = await llm_service.generate_response(
            user_input=stt_result.text,
            dialect=stt_result.dialect,
            history=history,
        )

        await ws_manager.send_json(
            connection_id,
            LLMResponseMessage(
                session_id=session_id,
                text=llm_response,
                dialect=stt_result.dialect.value,
            ).model_dump(),
        )

        # Step 4: TTS 语音合成
        logger.info(f"开始 TTS 合成: dialect={stt_result.dialect.value}")
        tts_result = await tts_service.synthesize(llm_response, stt_result.dialect)

        await ws_manager.send_json(
            connection_id,
            AudioResponseMessage(
                session_id=session_id,
                audio_data=tts_result.audio_base64,
                audio_format=tts_result.audio_format,
                duration_ms=tts_result.duration_ms,
                text=llm_response,
            ).model_dump(),
        )

        # Step 5: 保存对话历史
        session_manager.add_turn(session_id, stt_result.text, llm_response)

        logger.info(f"完整对话完成: session={session_id}")

    except Exception as e:
        logger.exception(f"处理录音失败: {e}")
        await ws_manager.send_json(
            connection_id,
            ErrorMessage(
                session_id=session_id,
                error_code="PROCESSING_ERROR",
                message=f"处理失败: {str(e)}",
            ).model_dump(),
        )


async def _handle_cancel(data: dict):
    """处理取消请求"""
    session_id = data.get("session_id")
    session = session_manager.get_session(session_id)
    if session:
        session.clear_audio_buffer()
    logger.info(f"取消录音: session={session_id}")


async def _handle_set_dialect(data: dict):
    """处理手动设置方言"""
    session_id = data.get("session_id")
    dialect_str = data.get("dialect", "")

    session = session_manager.get_session(session_id)
    if session:
        try:
            dialect = DialectType(dialect_str)
            session.manual_dialect = dialect
            logger.info(f"手动设置方言: session={session_id}, dialect={dialect.value}")
        except ValueError:
            logger.warning(f"无效方言类型: {dialect_str}")
