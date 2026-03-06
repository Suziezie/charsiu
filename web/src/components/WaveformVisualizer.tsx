import { useEffect, useRef } from 'react';
import './WaveformVisualizer.css';

interface WaveformVisualizerProps {
  isActive: boolean;
  volumeLevel?: number;
  color?: string;
  barCount?: number;
}

export function WaveformVisualizer({
  isActive,
  volumeLevel,
  color = '#FF6B35',
  barCount = 7,
}: WaveformVisualizerProps) {
  const barsRef = useRef<HTMLDivElement[]>([]);

  useEffect(() => {
    if (!isActive) {
      barsRef.current.forEach((bar) => {
        if (bar) bar.style.transform = 'scaleY(0.3)';
      });
      return;
    }

    // 如果有真实音量数据，用音量驱动
    if (volumeLevel !== undefined) {
      // 将 RMS (通常 0~0.3) 映射到可视范围 0.3~1.0
      const normalized = Math.min(1.0, volumeLevel * 5);
      barsRef.current.forEach((bar, i) => {
        if (!bar) return;
        // 每根柱子加微小偏移，增加动态感
        const offset = (Math.sin(Date.now() / 200 + i * 1.2) + 1) * 0.08;
        const scale = 0.3 + (normalized * 0.7 + offset) * (0.7 + 0.3 * Math.sin(i * 0.9));
        bar.style.transform = `scaleY(${Math.min(1, scale)})`;
      });
      return;
    }

    // 无音量数据时使用随机动画（fallback）
    const intervals = barsRef.current.map((bar, i) => {
      if (!bar) return null;
      
      return setInterval(() => {
        const scale = 0.3 + Math.random() * 0.7;
        bar.style.transform = `scaleY(${scale})`;
      }, 100 + i * 50);
    });

    return () => {
      intervals.forEach((interval) => {
        if (interval) clearInterval(interval);
      });
    };
  }, [isActive, volumeLevel]);

  return (
    <div className="waveform-container">
      {Array.from({ length: barCount }).map((_, index) => (
        <div
          key={index}
          ref={(el) => {
            if (el) barsRef.current[index] = el;
          }}
          className="waveform-bar"
          style={{ backgroundColor: isActive ? color : '#E0E0E0' }}
        />
      ))}
    </div>
  );
}
