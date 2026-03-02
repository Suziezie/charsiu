import { useCallback, useEffect, useRef, useMemo } from 'react';
import { useConversationStore } from '../stores/conversationStore';
import { useSettingsStore } from '../stores/settingsStore';
import { wsService } from '../services/websocket';
import { audioService } from '../services/audio';
import { VoiceButton } from '../components/VoiceButton';
import { WaveformVisualizer } from '../components/WaveformVisualizer';
import { TranscriptionDisplay } from '../components/TranscriptionDisplay';
import { DialectSelector } from '../components/DialectSelector';
import { getDialectInfo } from '../constants/dialects';
import { getI18n } from '../constants/i18n';
import type { ServerMessage, DialectType } from '../types/messages';
import './HomePage.css';

interface HomePageProps {
  onNavigateSettings: () => void;
}

export function HomePage({ onNavigateSettings }: HomePageProps) {
  const {
    sessionId,
    recordingState,
    currentTranscription,
    currentResponse,
    messages,
    error,
    setSessionId,
    setRecordingState,
    setTranscription,
    setResponse,
    appendResponse,
    addMessage,
    setError,
  } = useConversationStore();

  const { selectedDialect, setSelectedDialect, language } = useSettingsStore();
  const t = useMemo(() => getI18n(language), [language]);
  const sessionIdRef = useRef<string>(sessionId || generateSessionId());
  const initSentRef = useRef<boolean>(false);
  const greetingReceivedRef = useRef<boolean>(false);
  const greetingAudioPendingRef = useRef<boolean>(false);

  useEffect(() => {
    if (!sessionId) {
      const newId = generateSessionId();
      sessionIdRef.current = newId;
      setSessionId(newId);
    }
  }, [sessionId, setSessionId]);

  // WebSocket 连接和消息处理
  useEffect(() => {
    wsService.connect();

    // 连接成功后发送初始化消息，触发开场白（只发送一次）
    const unsubConnect = wsService.onConnect(() => {
      if (!initSentRef.current) {
        initSentRef.current = true;
        console.log('[HomePage] WebSocket connected, sending init message');
        wsService.send({
          type: 'init',
          session_id: sessionIdRef.current,
          dialect: selectedDialect,
        });
      }
    });

    const unsubscribe = wsService.onMessage((message: ServerMessage) => {
      switch (message.type) {
        case 'greeting':
          // 开场白消息 —— 显示 AI 介绍（只处理一次）
          if (!greetingReceivedRef.current) {
            greetingReceivedRef.current = true;
            greetingAudioPendingRef.current = true; // 标记下一个 audio_response 是开场白语音
            addMessage({
              id: 'greeting_' + Date.now().toString(),
              role: 'assistant',
              text: message.text,
              dialect: message.dialect,
              timestamp: Date.now(),
            });
          }
          break;

        case 'transcription_complete':
          setTranscription(message.text);
          addMessage({
            id: Date.now().toString(),
            role: 'user',
            text: message.text,
            dialect: message.dialect,
            timestamp: Date.now(),
          });
          setTranscription(null);
          break;

        case 'llm_chunk':
          // 流式 LLM 文本块
          if (!message.done) {
            appendResponse(message.chunk);
          }
          break;

        case 'llm_response':
          setResponse(message.text);
          break;

        case 'audio_response':
          console.log('[HomePage] 收到 audio_response:', {
            format: message.audio_format,
            duration: message.duration_ms,
            dataLength: message.audio_data?.length || 0,
            textPreview: message.text?.slice(0, 50),
          });
          // 如果是开场白的语音，只播放音频，不再重复添加消息
          if (greetingAudioPendingRef.current) {
            greetingAudioPendingRef.current = false;
            setRecordingState('playing');
            console.log('[HomePage] 播放开场白语音...');
            audioService
              .playBase64Audio(message.audio_data, message.audio_format)
              .then(() => {
                console.log('[HomePage] 开场白语音播放完成');
                setRecordingState('idle');
              })
              .catch((err) => {
                console.error('[HomePage] Audio playback error:', err);
                setRecordingState('idle');
              });
          } else {
            addMessage({
              id: Date.now().toString(),
              role: 'assistant',
              text: message.text,
              dialect: selectedDialect,
              audioData: message.audio_data,
              timestamp: Date.now(),
            });
            setTranscription(null);
            setResponse(null);
            setRecordingState('playing');
            console.log('[HomePage] 调用 audioService.playBase64Audio...');
            audioService
              .playBase64Audio(message.audio_data, message.audio_format)
              .then(() => {
                console.log('[HomePage] 音频播放完成');
                setRecordingState('idle');
              })
              .catch((err) => {
                console.error('[HomePage] Audio playback error:', err);
                setRecordingState('idle');
              });
          }
          break;

        case 'error':
          setError(message.message);
          break;
      }
    });

    return () => {
      unsubConnect();
      unsubscribe();
      wsService.disconnect();
    };
  }, [selectedDialect, setTranscription, addMessage, setResponse, appendResponse, setRecordingState, setError]);

  const handlePressIn = useCallback(async () => {
    setError(null);
    // 不清空之前的转录和回复，保留历史记录
    setTranscription(null);
    setResponse(null);
    setRecordingState('recording');

    // 通知服务器开始录音
    wsService.send({
      type: 'start_recording',
      session_id: sessionIdRef.current,
      timestamp: Date.now(),
    });

    // 设置方言
    wsService.send({
      type: 'set_dialect',
      session_id: sessionIdRef.current,
      dialect: selectedDialect,
    });

    // 开始录音
    try {
      await audioService.startRecording();
    } catch (err) {
      console.error('Recording start error:', err);
      setError('无法启动录音，请检查麦克风权限');
      setRecordingState('error');
    }
  }, [selectedDialect, setError, setRecordingState, setTranscription, setResponse]);

  const handlePressOut = useCallback(async () => {
    setRecordingState('processing');

    try {
      const audioBase64 = await audioService.stopRecording();

      if (audioBase64) {
        // 发送音频数据
        wsService.send({
          type: 'audio_chunk',
          session_id: sessionIdRef.current,
          sequence: 0,
          audio_data: audioBase64,
          format: 'pcm_16khz_16bit_mono',
        });

        // 发送停止录音信号
        wsService.send({
          type: 'stop_recording',
          session_id: sessionIdRef.current,
          timestamp: Date.now(),
        });
      } else {
        setError('录音失败，请重试');
        setRecordingState('idle');
      }
    } catch (err) {
      console.error('Recording stop error:', err);
      setError('处理录音时出错');
      setRecordingState('idle');
    }
  }, [setRecordingState, setError]);

  const handleDialectChange = useCallback(
    (dialect: DialectType) => {
      setSelectedDialect(dialect);
      if (sessionIdRef.current) {
        wsService.send({
          type: 'set_dialect',
          session_id: sessionIdRef.current,
          dialect,
        });
      }
    },
    [setSelectedDialect],
  );

  const dialectInfo = getDialectInfo(selectedDialect);

  // 根据语言获取方言显示名称
  const getCurrentDialectName = (): string => {
    switch (selectedDialect) {
      case 'cantonese':
        return t.cantonese;
      case 'taiwanese':
        return t.taiwanese;
      default:
        return dialectInfo.displayName;
    }
  };

  return (
    <div className="home-page">
      {/* Header */}
      <header className="header">
        <div className="header-left">
          <h1 className="title">{t.appName}</h1>
          <span className="subtitle">Char Siu</span>
        </div>
        <button className="settings-btn" onClick={onNavigateSettings}>
          ⚙️
        </button>
      </header>

      {/* 方言选择器 */}
      <DialectSelector
        selectedDialect={selectedDialect}
        onSelect={handleDialectChange}
      />

      {/* 当前方言指示器 */}
      <div className="dialect-indicator">
        {dialectInfo.emoji} {t.selectDialect}: {getCurrentDialectName()}
      </div>

      {/* 波形可视化 */}
      <WaveformVisualizer
        isActive={recordingState === 'recording'}
        color={recordingState === 'recording' ? '#FF3B30' : '#FF6B35'}
      />

      {/* 对话内容 */}
      <TranscriptionDisplay
        userText={currentTranscription}
        responseText={currentResponse}
        isProcessing={recordingState === 'processing'}
        messages={messages}
      />

      {/* 错误提示 */}
      {error && (
        <div className="error-container">
          <p className="error-text">{error}</p>
        </div>
      )}

      {/* 语音按钮 */}
      <VoiceButton
        recordingState={recordingState}
        onPressIn={handlePressIn}
        onPressOut={handlePressOut}
      />

      <div className="footer" />
    </div>
  );
}

function generateSessionId(): string {
  return 'session_' + Date.now().toString(36) + '_' + Math.random().toString(36).slice(2, 8);
}
