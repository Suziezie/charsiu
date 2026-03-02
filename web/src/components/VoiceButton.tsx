import { useCallback, useRef, useMemo } from 'react';
import type { RecordingState } from '../types/messages';
import { useSettingsStore } from '../stores/settingsStore';
import { getI18n } from '../constants/i18n';
import './VoiceButton.css';

interface VoiceButtonProps {
  recordingState: RecordingState;
  onPressIn: () => void;
  onPressOut: () => void;
}

export function VoiceButton({ recordingState, onPressIn, onPressOut }: VoiceButtonProps) {
  const isPressedRef = useRef(false);
  const { language } = useSettingsStore();
  const t = useMemo(() => getI18n(language), [language]);

  const isRecording = recordingState === 'recording';
  const isProcessing = recordingState === 'processing';
  const isPlaying = recordingState === 'playing';
  const isDisabled = isProcessing || isPlaying;

  const handlePressStart = useCallback((e: React.MouseEvent | React.TouchEvent) => {
    e.preventDefault();
    if (isDisabled || isPressedRef.current) return;
    console.log('[VoiceButton] Press start');
    isPressedRef.current = true;
    onPressIn();
  }, [isDisabled, onPressIn]);

  const handlePressEnd = useCallback((e: React.MouseEvent | React.TouchEvent) => {
    e.preventDefault();
    if (!isPressedRef.current) return;
    console.log('[VoiceButton] Press end');
    isPressedRef.current = false;
    onPressOut();
  }, [onPressOut]);

  const getStateClass = () => {
    if (isRecording) return 'recording';
    if (isProcessing) return 'processing';
    if (isPlaying) return 'playing';
    return 'idle';
  };

  const getIcon = () => {
    if (isProcessing) return '⏳';
    if (isPlaying) return '🔊';
    return '🎤';
  };

  const getLabel = () => {
    if (isRecording) return language === 'zh-TW' ? '鬆開結束' : '松开结束';
    if (isProcessing) return t.processing;
    if (isPlaying) return t.playing;
    return language === 'zh-TW' ? '按住說話' : '按住说话';
  };

  return (
    <div className="voice-button-container">
      {/* 脉冲动画 */}
      <div className={`pulse-ring ${isRecording ? 'active' : ''}`} />
      
      {/* 主按钮 */}
      <button
        className={`voice-button ${getStateClass()} ${isRecording ? 'pressed' : ''}`}
        onMouseDown={handlePressStart}
        onMouseUp={handlePressEnd}
        onMouseLeave={handlePressEnd}
        onTouchStart={handlePressStart}
        onTouchEnd={handlePressEnd}
        onTouchCancel={handlePressEnd}
        disabled={isDisabled}
      >
        <span className="icon">{getIcon()}</span>
        <span className="label">{getLabel()}</span>
      </button>
    </div>
  );
}
