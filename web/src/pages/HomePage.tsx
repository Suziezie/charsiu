import { useCallback, useEffect, useRef, useMemo, useState } from 'react';
import { useConversationStore } from '../stores/conversationStore';
import { useSettingsStore } from '../stores/settingsStore';
import { useChatHistoryStore } from '../stores/chatHistoryStore';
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
  activeSessionId: string | null;
  onSelectSession: (sessionId: string) => void;
  onNewChat: () => void;
  currentTitle?: string;
  onUpdateTitle?: (title: string) => void;
}

export function HomePage({ activeSessionId, onSelectSession, onNewChat, currentTitle, onUpdateTitle }: HomePageProps) {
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
    addMessage,
    setError,
    reset,
  } = useConversationStore();

  const { selectedDialect, setSelectedDialect, language } = useSettingsStore();
  const { addMessageToCurrentSession, getSessionById, updateSessionTitle } = useChatHistoryStore();
  const t = useMemo(() => getI18n(language), [language]);
  const sessionIdRef = useRef<string>(sessionId || generateSessionId());
  const [volumeLevel, setVolumeLevel] = useState(0);

  // 使用一个 ref 来跟踪当前会话是否已生成标题（避免组件重渲染时重置）
  const sessionTitleGeneratedRef = useRef<Set<string>>(new Set());

  // 生成智能标题（基于用户的第一条消息）
  const generateSmartTitle = (firstMessage: string): string => {
    // 截取前 20 个字作为标题
    const maxLength = 20;
    if (firstMessage.length <= maxLength) {
      return firstMessage;
    }
    return firstMessage.substring(0, maxLength) + '...';
  };

  // 如果选择了历史会话，加载该会话的消息
  useEffect(() => {
    // 清理之前的定时器
    const timers: number[] = [];

    if (activeSessionId) {
      const session = getSessionById(activeSessionId);
      if (session && session.messages.length > 0) {
        console.log('加载历史会话:', session.title, '消息数量:', session.messages.length);
        // 先重置 conversationStore 中的 messages，再加载新会话的消息
        reset();
        // 清空当前转录和回复
        setTranscription(null);
        setResponse(null);
        // 将历史消息添加到当前显示（一条一条添加，避免覆盖）
        session.messages.forEach((msg, index) => {
          const timer = setTimeout(() => {
            addMessage(msg);
          }, index * 100); // 逐条显示，有动画效果
          timers.push(timer);
        });
        // 标记已生成过标题（因为这是历史会话）
        sessionTitleGeneratedRef.current.add(activeSessionId);
      } else {
        // 如果是新会话（没有消息），确保状态是干净的
        console.log('新对话，无历史消息');
        // 重置所有状态
        reset();
        setTranscription(null);
        setResponse(null);
        // 重置标题生成标记，允许重新生成标题
        sessionTitleGeneratedRef.current.delete(activeSessionId);
      }
    }

    // 清理函数
    return () => {
      timers.forEach(timer => clearTimeout(timer));
    };
  }, [activeSessionId]);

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

    // 连接成功后立即发送 init 消息，获取 greeting
    const unsubscribeConnect = wsService.onConnect(() => {
      console.log('[HomePage] WebSocket 已连接，发送 init 消息');
      wsService.send({
        type: 'init',
        session_id: sessionIdRef.current,
        dialect: selectedDialect,
      });
    });

    const unsubscribeMessage = wsService.onMessage((message: ServerMessage) => {
      switch (message.type) {
        case 'greeting':
          // 开场白消息
          console.log('[HomePage] 收到 greeting:', message.text);
          setResponse(message.text);
          // 如果有音频数据，直接播放
          if (message.audio_data) {
            setRecordingState('playing');
            audioService
              .playBase64Audio(message.audio_data, message.audio_format || 'wav')
              .then(() => setRecordingState('idle'))
              .catch((err) => {
                console.error('[HomePage] Greeting audio playback error:', err);
                setRecordingState('idle');
              });
          }
          break;

        case 'transcription_complete':
          setTranscription(message.text);
          const userMsg = {
            id: Date.now().toString(),
            role: 'user' as const,
            text: message.text,
            dialect: message.dialect,
            timestamp: Date.now(),
          };
          addMessage(userMsg);
          // 添加消息并获取实际使用的会话 ID
          const actualSessionId = addMessageToCurrentSession(userMsg);
          console.log('消息添加到会话:', actualSessionId);

          // 如果是第一条消息且还未生成标题，生成智能标题
          if (actualSessionId && !sessionTitleGeneratedRef.current.has(actualSessionId)) {
            sessionTitleGeneratedRef.current.add(actualSessionId);
            const generatedTitle = generateSmartTitle(message.text);
            console.log('生成新标题:', generatedTitle, '会话 ID:', actualSessionId);
            // 同时存储标题和原始消息
            updateSessionTitle(actualSessionId, generatedTitle, message.text);
            // 验证更新后的标题
            setTimeout(() => {
              const session = getSessionById(actualSessionId);
              console.log('更新后会话标题:', session?.title, '原始消息:', session?.originalFirstMessage);
            }, 100);
          }

          // 用户消息已保存到历史，清空当前转录显示
          setTranscription(null);
          break;

        case 'llm_chunk':
          // 流式 LLM 文本：追加到当前回复
          setResponse((prev: string | null) => (prev || '') + message.chunk);
          break;

        case 'llm_response':
          // LLM 完整回答
          setResponse(message.text);
          break;

        case 'audio_response':
          console.log('[HomePage] 收到 audio_response:', {
            format: message.audio_format,
            duration: message.duration_ms,
            dataLength: message.audio_data?.length || 0,
            textPreview: message.text?.slice(0, 50),
          });
          const assistantMsg = {
            id: Date.now().toString(),
            role: 'assistant' as const,
            text: message.text,
            dialect: selectedDialect,
            audioData: message.audio_data,
            timestamp: Date.now(),
          };
          addMessage(assistantMsg);
          addMessageToCurrentSession(assistantMsg);
          // 清空当前显示，已保存到历史记录
          setTranscription(null);
          setResponse(null);
          setRecordingState('playing');
          // 直接播放音频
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
          break;

        case 'error':
          setError(message.message);
          setRecordingState('idle');
          break;
      }
    });

    return () => {
      unsubscribeConnect();
      unsubscribeMessage();
      wsService.disconnect();
    };
  }, [selectedDialect, setTranscription, addMessage, setResponse, setRecordingState, setError]);

  const handlePressIn = useCallback(async () => {
    setError(null);
    // 清空当前转录和回复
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
      audioService.onVolumeChange(setVolumeLevel);
      await audioService.startRecording();
    } catch (err) {
      console.error('Recording start error:', err);
      setError('无法启动录音，请检查麦克风权限');
      setRecordingState('error');
    }
  }, [selectedDialect, setError, setRecordingState, setTranscription, setResponse]);

  const handlePressOut = useCallback(async () => {
    setRecordingState('processing');
    setVolumeLevel(0);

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
      {/* 新对话按钮 */}
      <button className="new-chat-btn" onClick={onNewChat}>
        ➕ 新对话
      </button>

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
        volumeLevel={volumeLevel}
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
