"""
叉烧后端 WebSocket 端到端测试脚本。
模拟客户端发送录音并接收完整的 STT → LLM → TTS 流程。
"""
import asyncio
import base64
import json
import sys

import websockets


WS_URL = "ws://127.0.0.1:8000/ws"
SESSION_ID = "test_session_001"


def make_fake_audio(duration_ms: int = 2000) -> str:
    """生成假的 PCM 音频数据 (静音)"""
    sample_rate = 16000
    num_samples = int(sample_rate * duration_ms / 1000)
    pcm_bytes = b"\x00\x80" * num_samples  # 16-bit silence
    return base64.b64encode(pcm_bytes).decode("utf-8")


async def test_full_flow():
    print("=== 叉烧 WebSocket 端到端测试 ===\n")

    try:
        async with websockets.connect(WS_URL) as ws:
            print("[1] WebSocket 连接成功")

            # Step 1: 发送 start_recording
            start_msg = {
                "type": "start_recording",
                "session_id": SESSION_ID,
                "timestamp": 1000000,
            }
            await ws.send(json.dumps(start_msg))
            print("[2] 发送 start_recording")

            response = await asyncio.wait_for(ws.recv(), timeout=5)
            data = json.loads(response)
            assert data["type"] == "recording_started", f"Expected recording_started, got {data['type']}"
            print(f"    -> 收到: {data['type']} (status={data.get('status')})")

            # Step 2: 设置方言为粤语
            dialect_msg = {
                "type": "set_dialect",
                "session_id": SESSION_ID,
                "dialect": "cantonese",
            }
            await ws.send(json.dumps(dialect_msg))
            print("[3] 设置方言: cantonese (粤语)")

            # Step 3: 发送音频数据
            fake_audio = make_fake_audio(2000)
            chunk_msg = {
                "type": "audio_chunk",
                "session_id": SESSION_ID,
                "sequence": 0,
                "audio_data": fake_audio,
                "format": "pcm_16khz_16bit_mono",
            }
            await ws.send(json.dumps(chunk_msg))
            print(f"[4] 发送音频数据 ({len(fake_audio)} bytes base64)")

            # Step 4: 发送 stop_recording
            stop_msg = {
                "type": "stop_recording",
                "session_id": SESSION_ID,
                "timestamp": 1002000,
            }
            await ws.send(json.dumps(stop_msg))
            print("[5] 发送 stop_recording")

            # Step 5: 接收后续消息
            print("\n--- 等待服务端响应 ---\n")

            received_types = set()
            for _ in range(10):  # 最多接收 10 条消息
                try:
                    response = await asyncio.wait_for(ws.recv(), timeout=10)
                    data = json.loads(response)
                    msg_type = data.get("type", "unknown")
                    received_types.add(msg_type)

                    if msg_type == "transcription_complete":
                        print(f"  [STT] 识别完成: \"{data.get('text')}\"")
                        print(f"         方言: {data.get('dialect')}, 置信度: {data.get('confidence')}")

                    elif msg_type == "llm_response":
                        print(f"  [LLM] 方言回答: \"{data.get('text')}\"")
                        print(f"         方言: {data.get('dialect')}")

                    elif msg_type == "audio_response":
                        audio_len = len(data.get("audio_data", ""))
                        print(f"  [TTS] 音频响应: {audio_len} bytes (base64)")
                        print(f"         格式: {data.get('audio_format')}, 时长: {data.get('duration_ms')}ms")
                        print(f"         文本: \"{data.get('text')}\"")

                    elif msg_type == "error":
                        print(f"  [ERROR] {data.get('error_code')}: {data.get('message')}")

                    else:
                        print(f"  [{msg_type}] {json.dumps(data, ensure_ascii=False)[:100]}")

                    # 收到 audio_response 说明完整流程结束
                    if msg_type == "audio_response":
                        break

                except asyncio.TimeoutError:
                    print("  (等待超时)")
                    break

            # 验证结果
            print("\n--- 测试结果 ---\n")
            expected = {"transcription_complete", "llm_response", "audio_response"}
            missing = expected - received_types
            if not missing:
                print("  PASS: 完整流程测试通过!")
                print(f"  收到的消息类型: {received_types}")
            else:
                print(f"  FAIL: 缺少消息类型: {missing}")
                print(f"  实际收到: {received_types}")
                sys.exit(1)

    except ConnectionRefusedError:
        print("ERROR: 无法连接到后端服务。请先启动后端:")
        print("  cd backend && python3 -m uvicorn app.main:app --port 8000")
        sys.exit(1)
    except Exception as e:
        print(f"ERROR: {e}")
        sys.exit(1)


if __name__ == "__main__":
    asyncio.run(test_full_flow())
