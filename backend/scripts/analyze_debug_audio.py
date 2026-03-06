#!/usr/bin/env python3
"""
analyze_debug_audio.py
分析 debug_audio/ 目录下的 WAV 录音文件，输出音质诊断报告。
指标：RMS 能量、峰值电平、削波率、静音比例、估算信噪比、低频能量占比。

用法: python backend/scripts/analyze_debug_audio.py
"""

import os
import wave
import struct
import sys
from pathlib import Path

import numpy as np

# 分析参数
FRAME_LENGTH_MS = 25        # 帧长 (ms)
FRAME_STEP_MS = 10          # 帧步 (ms)
SILENCE_RMS_THRESHOLD = 0.02  # 静音 RMS 阈值 (归一化)
CLIPPING_THRESHOLD = 0.99   # 削波检测阈值 (归一化)

DEBUG_AUDIO_DIR = Path(__file__).resolve().parent.parent / "debug_audio"


def read_wav(filepath: str) -> tuple:
    """读取 WAV 文件，返回 (归一化 float32 samples, sample_rate)"""
    with wave.open(filepath, "rb") as wf:
        sr = wf.getframerate()
        n_frames = wf.getnframes()
        raw = wf.readframes(n_frames)
        samples = np.array(struct.unpack(f"<{n_frames}h", raw), dtype=np.float32)
        samples /= 32768.0  # 归一化到 [-1, 1]
    return samples, sr


def compute_rms(samples: np.ndarray) -> float:
    return float(np.sqrt(np.mean(samples ** 2)))


def compute_peak(samples: np.ndarray) -> float:
    return float(np.max(np.abs(samples)))


def compute_clipping_ratio(samples: np.ndarray) -> float:
    return float(np.mean(np.abs(samples) >= CLIPPING_THRESHOLD))


def frame_rms_values(samples: np.ndarray, sr: int) -> np.ndarray:
    """计算每帧的 RMS 值"""
    frame_len = int(sr * FRAME_LENGTH_MS / 1000)
    frame_step = int(sr * FRAME_STEP_MS / 1000)
    rms_list = []
    for start in range(0, len(samples) - frame_len + 1, frame_step):
        frame = samples[start : start + frame_len]
        rms_list.append(compute_rms(frame))
    return np.array(rms_list) if rms_list else np.array([0.0])


def compute_silence_ratio(frame_rms: np.ndarray) -> float:
    if len(frame_rms) == 0:
        return 1.0
    return float(np.mean(frame_rms < SILENCE_RMS_THRESHOLD))


def estimate_snr(frame_rms: np.ndarray) -> float:
    """估算信噪比 (dB): 语音帧 RMS vs 静音帧 RMS"""
    speech = frame_rms[frame_rms >= SILENCE_RMS_THRESHOLD]
    noise = frame_rms[frame_rms < SILENCE_RMS_THRESHOLD]
    if len(speech) == 0 or len(noise) == 0:
        return 0.0
    speech_rms = np.mean(speech)
    noise_rms = np.mean(noise)
    if noise_rms < 1e-10:
        return 60.0  # 极低噪声
    return float(20 * np.log10(speech_rms / noise_rms))


def compute_low_freq_ratio(samples: np.ndarray, sr: int, cutoff_hz: int = 80) -> float:
    """计算 cutoff_hz 以下频率的能量占总能量的比例"""
    n = len(samples)
    if n < 256:
        return 0.0
    fft = np.fft.rfft(samples)
    power = np.abs(fft) ** 2
    freqs = np.fft.rfftfreq(n, d=1.0 / sr)
    low_mask = freqs <= cutoff_hz
    total_power = np.sum(power)
    if total_power < 1e-20:
        return 0.0
    return float(np.sum(power[low_mask]) / total_power)


def analyze_file(filepath: str) -> dict:
    """分析单个 WAV 文件"""
    samples, sr = read_wav(filepath)
    duration = len(samples) / sr
    rms = compute_rms(samples)
    peak = compute_peak(samples)
    clip_ratio = compute_clipping_ratio(samples)
    frms = frame_rms_values(samples, sr)
    silence_ratio = compute_silence_ratio(frms)
    snr = estimate_snr(frms)
    low_freq = compute_low_freq_ratio(samples, sr)

    return {
        "file": os.path.basename(filepath),
        "duration": duration,
        "rms": rms,
        "rms_db": 20 * np.log10(rms) if rms > 1e-10 else -100,
        "peak": peak,
        "peak_db": 20 * np.log10(peak) if peak > 1e-10 else -100,
        "clip_ratio": clip_ratio,
        "silence_ratio": silence_ratio,
        "snr_db": snr,
        "low_freq_pct": low_freq * 100,
    }


def print_report(results: list):
    """打印诊断报告"""
    if not results:
        print("没有找到 WAV 文件")
        return

    # 表头
    hdr = (
        f"{'文件名':<40} {'时长':>5} {'RMS(dB)':>8} {'峰值(dB)':>8} "
        f"{'削波%':>6} {'静音%':>6} {'SNR(dB)':>8} {'低频%':>6}"
    )
    print("=" * len(hdr))
    print("麦克风录音质量诊断报告")
    print(f"分析目录: {DEBUG_AUDIO_DIR}")
    print(f"文件数量: {len(results)}")
    print("=" * len(hdr))
    print(hdr)
    print("-" * len(hdr))

    for r in results:
        line = (
            f"{r['file']:<40} {r['duration']:>4.1f}s "
            f"{r['rms_db']:>7.1f} {r['peak_db']:>7.1f} "
            f"{r['clip_ratio']*100:>5.1f} {r['silence_ratio']*100:>5.1f} "
            f"{r['snr_db']:>7.1f} {r['low_freq_pct']:>5.1f}"
        )
        print(line)

    print("-" * len(hdr))

    # 汇总统计
    rms_vals = [r["rms_db"] for r in results]
    snr_vals = [r["snr_db"] for r in results]
    silence_vals = [r["silence_ratio"] for r in results]
    low_freq_vals = [r["low_freq_pct"] for r in results]
    clip_count = sum(1 for r in results if r["clip_ratio"] > 0.001)

    print("\n=== 汇总统计 ===")
    print(f"  平均 RMS:      {np.mean(rms_vals):.1f} dB  (范围 {np.min(rms_vals):.1f} ~ {np.max(rms_vals):.1f})")
    print(f"  平均 SNR:      {np.mean(snr_vals):.1f} dB  (范围 {np.min(snr_vals):.1f} ~ {np.max(snr_vals):.1f})")
    print(f"  平均静音比例:  {np.mean(silence_vals)*100:.1f}%")
    print(f"  平均低频占比:  {np.mean(low_freq_vals):.1f}%")
    print(f"  削波文件数:    {clip_count}/{len(results)}")

    # 问题诊断
    print("\n=== 问题诊断 ===")
    issues = []

    low_rms = [r for r in results if r["rms_db"] < -30]
    if low_rms:
        issues.append(f"  [音量过低] {len(low_rms)} 个文件 RMS < -30dB，可能麦克风增益不足或距离过远")
        for r in sorted(low_rms, key=lambda x: x["rms_db"])[:3]:
            issues.append(f"    - {r['file']}: RMS={r['rms_db']:.1f}dB")

    high_silence = [r for r in results if r["silence_ratio"] > 0.8]
    if high_silence:
        issues.append(f"  [大量静音] {len(high_silence)} 个文件静音比例 > 80%，可能录音未捕获到语音")
        for r in sorted(high_silence, key=lambda x: -x["silence_ratio"])[:3]:
            issues.append(f"    - {r['file']}: 静音{r['silence_ratio']*100:.0f}%")

    low_snr = [r for r in results if 0 < r["snr_db"] < 10]
    if low_snr:
        issues.append(f"  [信噪比低] {len(low_snr)} 个文件 SNR < 10dB，背景噪声较大")

    high_lf = [r for r in results if r["low_freq_pct"] > 20]
    if high_lf:
        issues.append(f"  [低频噪声] {len(high_lf)} 个文件 80Hz 以下能量 > 20%，建议添加高通滤波器")

    if clip_count > 0:
        issues.append(f"  [削波] {clip_count} 个文件存在削波，信号可能失真")

    if issues:
        for issue in issues:
            print(issue)
    else:
        print("  未发现明显音质问题")

    print()


def main():
    if not DEBUG_AUDIO_DIR.is_dir():
        print(f"错误: 目录不存在 {DEBUG_AUDIO_DIR}")
        sys.exit(1)

    wav_files = sorted(DEBUG_AUDIO_DIR.glob("*.wav"))
    if not wav_files:
        print(f"错误: {DEBUG_AUDIO_DIR} 中没有 WAV 文件")
        sys.exit(1)

    results = []
    for f in wav_files:
        try:
            r = analyze_file(str(f))
            results.append(r)
        except Exception as e:
            print(f"跳过 {f.name}: {e}")

    print_report(results)


if __name__ == "__main__":
    main()
