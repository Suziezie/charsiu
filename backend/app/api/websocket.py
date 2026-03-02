"""
WebSocket 端点 —— 核心编排逻辑

完整流程:
  start_recording → audio_chunk(s) → stop_recording
    → STT 识别 → RAG 纠错 → Agent (流式 tool calling) → TTS 合成

新增功能:
  - 开场白 (greeting): 连接后首次交互发送
  - 流式 LLM 响应 (llm_chunk): 逐块返回文本
  - 联网 Agent: 支持天气查询、菜谱搜索等工具调用
"""
import logging
import uuid

from fastapi import APIRouter, WebSocket, WebSocketDisconnect

from app.core.audio_processor import decode_audio_chunks, encode_audio
from app.core.websocket_manager import ws_manager
from app.models.dialect import DialectType
from app.models.websocket_messages import (
    AudioResponseMessage,
    ErrorMessage,
    GreetingMessage,
    LLMChunkMessage,
    LLMResponseMessage,
    RecordingStartedMessage,
    TranscriptionCompleteMessage,
)
from app.services.agent_service import agent_service
from app.services.session_manager import session_manager
from app.services.stt_service import stt_service
from app.services.tts_service import tts_service

logger = logging.getLogger("charsiu")

router = APIRouter()

# 开场白文本 (按方言)
GREETINGS = {
    DialectType.CANTONESE: (
        "你好呀！我係叉烧，你嘅粤语语音助手。"
        "我可以帮你查天气、想菜谱、同你倾偈，有咩可以帮到你？"
    ),
    DialectType.TAIWANESE: (
        "你好！我是叉烧，你的台语语音助手。"
        "我会使帮你查天气、想菜谱、佮你开讲，有啥物代志？"
    ),
}

# 已发送过开场白的会话 (按 session_id 追踪，防止重连重复发送)
_greeted_sessions: set = set()


@router.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket):
    connection_id = str(uuid.uuid4())
    logger.info(f"新 WebSocket 连接请求: {connection_id}")
    await ws_manager.connect(connection_id, websocket)
    logger.info(f"WebSocket 连接已建立: {connection_id}")

    try:
        while True:
            data = await websocket.receive_json()
            msg_type = data.get("type")

            if msg_type == "init":
                await _handle_init(connection_id, data)

            elif msg_type == "start_recording":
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


async def _handle_init(connection_id: str, data: dict):
    """
    处理初始化消息 —— WebSocket 连接后前端立即发送
    创建会话、设置方言、发送开场白
    """
    session_id = data.get("session_id", str(uuid.uuid4()))
    dialect_str = data.get("dialect", "cantonese")

    try:
        dialect = DialectType(dialect_str)
    except ValueError:
        dialect = DialectType.CANTONESE

    # 创建或获取会话
    session = session_manager.get_or_create_session(session_id)
    session.manual_dialect = dialect  # 设置用户选择的方言

    ws_manager._conn_session_map[connection_id] = session_id
    ws_manager._sessions[session_id] = session

    logger.info(f"初始化会话: session={session_id}, dialect={dialect.value}")

    # 首次连接发送开场白（按 session_id 追踪，防止重连重复发送）
    if session_id not in _greeted_sessions:
        _greeted_sessions.add(session_id)
        await _send_greeting(connection_id, session_id, dialect)


async def _handle_start_recording(connection_id: str, data: dict):
    """处理开始录音"""
    session_id = data.get("session_id", str(uuid.uuid4()))
    session = session_manager.get_or_create_session(session_id)
    session.clear_audio_buffer()

    ws_manager._conn_session_map[connection_id] = session_id
    ws_manager._sessions[session_id] = session

    await ws_manager.send_json(
        connection_id,
        RecordingStartedMessage(session_id=session_id).model_dump(),
    )
    logger.info(f"开始录音: session={session_id}")


async def _send_greeting(
    connection_id: str, session_id: str, dialect: DialectType
):
    """发送开场白 (文本 + 可选语音)"""
    greeting_text = GREETINGS.get(dialect, GREETINGS[DialectType.CANTONESE])

    # 先发送文本
    await ws_manager.send_json(
        connection_id,
        GreetingMessage(
            session_id=session_id,
            text=greeting_text,
            dialect=dialect.value,
        ).model_dump(),
    )
    logger.info(f"发送开场白: session={session_id}, dialect={dialect.value}")

    # 尝试合成开场白语音
    try:
        tts_result = await tts_service.synthesize(greeting_text, dialect)
        await ws_manager.send_json(
            connection_id,
            AudioResponseMessage(
                session_id=session_id,
                audio_data=tts_result.audio_base64,
                audio_format=tts_result.audio_format,
                duration_ms=tts_result.duration_ms,
                text=greeting_text,
            ).model_dump(),
        )
    except Exception as e:
        logger.warning(f"开场白语音合成失败: {e}")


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
    1. 合并音频
    2. STT 识别 (含 RAG 纠错)
    3. Agent 流式生成 (含 tool calling)
    4. TTS 合成语音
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

        if len(audio_bytes) < 3200:
            await ws_manager.send_json(
                connection_id,
                ErrorMessage(
                    session_id=session_id,
                    error_code="AUDIO_TOO_SHORT",
                    message="录音太短了，请重试",
                ).model_dump(),
            )
            return

        # Step 2: STT 语音识别 (内含 RAG 纠错)
        logger.info(f"开始 STT 识别: {len(audio_bytes)} bytes")
        stt_result = await stt_service.recognize(audio_bytes, session.active_dialect)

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

        # Step 3: Agent 流式生成回答 (含 tool calling)
        logger.info(f"开始 Agent 生成: dialect={stt_result.dialect.value}")
        history = session_manager.get_history(session_id)

        full_response = ""
        async for chunk in agent_service.generate_response_stream(
            user_input=stt_result.text,
            dialect=stt_result.dialect,
            history=history,
        ):
            full_response += chunk
            # 发送流式文本块
            await ws_manager.send_json(
                connection_id,
                LLMChunkMessage(
                    session_id=session_id,
                    chunk=chunk,
                    done=False,
                ).model_dump(),
            )

        # 发送完成标记
        await ws_manager.send_json(
            connection_id,
            LLMChunkMessage(
                session_id=session_id,
                chunk="",
                done=True,
            ).model_dump(),
        )

        # 发送完整回复 (兼容旧逻辑)
        await ws_manager.send_json(
            connection_id,
            LLMResponseMessage(
                session_id=session_id,
                text=full_response,
                dialect=stt_result.dialect.value,
            ).model_dump(),
        )

        # Step 4: TTS 语音合成
        logger.info(f"开始 TTS 合成: dialect={stt_result.dialect.value}")
        tts_result = await tts_service.synthesize(full_response, stt_result.dialect)

        await ws_manager.send_json(
            connection_id,
            AudioResponseMessage(
                session_id=session_id,
                audio_data=tts_result.audio_base64,
                audio_format=tts_result.audio_format,
                duration_ms=tts_result.duration_ms,
                text=full_response,
            ).model_dump(),
        )

        # Step 5: 保存对话历史
        session_manager.add_turn(session_id, stt_result.text, full_response)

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
