#!/usr/bin/env python3
"""
GPT-SoVITS 台语 TTS 数据准备脚本。

功能：
1. 将用户提供的原始音频切分为适合训练的短片段（5-15 秒）
2. 统一转换为 16kHz 单声道 16-bit WAV 格式
3. 生成训练所需的 filelist 标注文件

使用方式：
    python prepare_tts_data.py --input_dir ./raw_audio --output_dir ./training_data

前置条件：
    pip install pydub

原始音频要求：
    - 格式: WAV / MP3 / FLAC 均可
    - 内容: 台语朗读录音，环境尽量安静
    - 建议: 总时长 30 分钟以上，单次录音不超过 5 分钟
"""

import argparse
import os
import sys
from pathlib import Path


def check_dependencies():
    try:
        from pydub import AudioSegment
        from pydub.silence import detect_nonsilent
    except ImportError:
        print("错误: 缺少 pydub 依赖。请执行: pip install pydub")
        print("提示: pydub 需要 ffmpeg，请确保已安装: brew install ffmpeg (macOS)")
        sys.exit(1)


def convert_to_standard_format(audio_path: Path) -> "AudioSegment":
    """将音频转换为标准格式: 16kHz 单声道 16-bit"""
    from pydub import AudioSegment

    audio = AudioSegment.from_file(str(audio_path))
    audio = audio.set_frame_rate(16000)
    audio = audio.set_channels(1)
    audio = audio.set_sample_width(2)  # 16-bit
    return audio


def split_by_silence(
    audio: "AudioSegment",
    min_silence_len: int = 500,
    silence_thresh: int = -40,
    min_segment_len: int = 3000,
    max_segment_len: int = 15000,
) -> list:
    """
    按静音段切分音频。

    Args:
        audio: 输入音频
        min_silence_len: 最短静音时长(ms)
        silence_thresh: 静音阈值(dBFS)
        min_segment_len: 最短片段时长(ms)
        max_segment_len: 最长片段时长(ms)

    Returns:
        list of AudioSegment
    """
    from pydub.silence import detect_nonsilent

    nonsilent_ranges = detect_nonsilent(
        audio,
        min_silence_len=min_silence_len,
        silence_thresh=silence_thresh,
    )

    segments = []
    for start, end in nonsilent_ranges:
        # 前后各留 200ms 余量
        start = max(0, start - 200)
        end = min(len(audio), end + 200)
        segment = audio[start:end]

        duration = len(segment)
        if duration < min_segment_len:
            continue
        if duration > max_segment_len:
            # 超长片段按 max_segment_len 强制切分
            for i in range(0, duration, max_segment_len):
                sub = segment[i : i + max_segment_len]
                if len(sub) >= min_segment_len:
                    segments.append(sub)
        else:
            segments.append(segment)

    return segments


def process_directory(input_dir: Path, output_dir: Path):
    """处理整个目录的音频文件"""
    wav_dir = output_dir / "wavs"
    wav_dir.mkdir(parents=True, exist_ok=True)

    supported_formats = {".wav", ".mp3", ".flac", ".ogg", ".m4a"}
    audio_files = [
        f for f in input_dir.iterdir()
        if f.suffix.lower() in supported_formats
    ]

    if not audio_files:
        print(f"错误: {input_dir} 中未找到支持的音频文件")
        print(f"支持的格式: {', '.join(supported_formats)}")
        return

    print(f"找到 {len(audio_files)} 个音频文件")

    filelist_entries = []
    total_segments = 0
    total_duration_s = 0.0

    for audio_file in sorted(audio_files):
        print(f"\n处理: {audio_file.name}")

        try:
            audio = convert_to_standard_format(audio_file)
            print(f"  原始时长: {len(audio) / 1000:.1f}s")

            segments = split_by_silence(audio)
            print(f"  切分为 {len(segments)} 个片段")

            for i, segment in enumerate(segments):
                segment_name = f"{audio_file.stem}_{i:04d}"
                segment_path = wav_dir / f"{segment_name}.wav"

                segment.export(str(segment_path), format="wav")

                duration_s = len(segment) / 1000.0
                total_duration_s += duration_s
                total_segments += 1

                # GPT-SoVITS filelist 格式:
                # wav_path|speaker_name|language|text
                # 文本需要后续人工标注，先留空
                filelist_entries.append(
                    f"wavs/{segment_name}.wav|speaker|taiwanese|"
                )

                print(f"  [{i+1}/{len(segments)}] {segment_name}.wav ({duration_s:.1f}s)")

        except Exception as e:
            print(f"  处理失败: {e}")

    # 写入 filelist
    filelist_path = output_dir / "filelist.txt"
    with open(filelist_path, "w", encoding="utf-8") as f:
        f.write("\n".join(filelist_entries))

    print(f"\n{'='*50}")
    print(f"处理完成!")
    print(f"  总片段数: {total_segments}")
    print(f"  总时长: {total_duration_s / 60:.1f} 分钟")
    print(f"  输出目录: {wav_dir}")
    print(f"  标注文件: {filelist_path}")
    print(f"\n下一步:")
    print(f"  1. 编辑 {filelist_path}，为每条音频补充台语文本标注")
    print(f"  2. 格式: wavs/xxx.wav|speaker|taiwanese|台语文本内容")
    print(f"  3. 标注完成后，即可用于 GPT-SoVITS 模型训练")


def main():
    parser = argparse.ArgumentParser(
        description="GPT-SoVITS 台语 TTS 数据准备工具",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
示例:
    python prepare_tts_data.py --input_dir ./raw_audio --output_dir ./training_data

原始音频要求:
    - 格式: WAV / MP3 / FLAC / OGG / M4A
    - 内容: 台语朗读录音，环境尽量安静
    - 建议: 总时长 30 分钟以上
        """,
    )
    parser.add_argument(
        "--input_dir",
        type=Path,
        required=True,
        help="原始音频文件目录",
    )
    parser.add_argument(
        "--output_dir",
        type=Path,
        default=Path("./training_data"),
        help="输出目录 (默认: ./training_data)",
    )

    args = parser.parse_args()

    if not args.input_dir.exists():
        print(f"错误: 输入目录不存在: {args.input_dir}")
        sys.exit(1)

    check_dependencies()
    process_directory(args.input_dir, args.output_dir)


if __name__ == "__main__":
    main()
