import { useEffect, useRef } from 'react';
import './WaveformVisualizer.css';

interface WaveformVisualizerProps {
  isActive: boolean;
  color?: string;
  barCount?: number;
}

export function WaveformVisualizer({
  isActive,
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
  }, [isActive]);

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
