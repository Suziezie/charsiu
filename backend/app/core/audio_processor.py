import base64
import logging

logger = logging.getLogger("charsiu.audio")


def decode_audio_chunks(chunks: list[str]) -> bytes:
    """将 base64 编码的音频块列表合并为原始 PCM 字节"""
    raw_bytes = b""
    for chunk in chunks:
        raw_bytes += base64.b64decode(chunk)
    return raw_bytes


def encode_audio(audio_bytes: bytes) -> str:
    """将音频字节编码为 base64 字符串"""
    return base64.b64encode(audio_bytes).decode("utf-8")


def validate_audio_data(audio_data: str) -> bool:
    """验证 base64 音频数据是否有效"""
    try:
        decoded = base64.b64decode(audio_data)
        return len(decoded) > 0
    except Exception:
        return False


def estimate_duration_ms(pcm_bytes: bytes, sample_rate: int = 16000, bits_per_sample: int = 16, channels: int = 1) -> int:
    """估算 PCM 音频时长(毫秒)"""
    bytes_per_sample = bits_per_sample // 8
    total_samples = len(pcm_bytes) // (bytes_per_sample * channels)
    return int(total_samples / sample_rate * 1000)
