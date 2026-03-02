import { useEffect, useRef, useMemo } from 'react';
import './TranscriptionDisplay.css';
import type { ConversationMessage } from '../types/messages';
import { useSettingsStore } from '../stores/settingsStore';
import { getI18n } from '../constants/i18n';
import { convertByLanguage } from '../services/chineseConverter';

interface TranscriptionDisplayProps {
  userText: string | null;
  responseText: string | null;
  isProcessing: boolean;
  messages: ConversationMessage[];
}

export function TranscriptionDisplay({
  userText,
  responseText,
  isProcessing,
  messages,
}: TranscriptionDisplayProps) {
  const containerRef = useRef<HTMLDivElement>(null);
  const { language } = useSettingsStore();
  const t = useMemo(() => getI18n(language), [language]);
  const hasContent = messages.length > 0 || userText || responseText || isProcessing;

  // 转换文本为当前语言设置
  const convertText = (text: string): string => {
    return convertByLanguage(text, language);
  };

  // 自动滚动到底部
  useEffect(() => {
    if (containerRef.current) {
      containerRef.current.scrollTop = containerRef.current.scrollHeight;
    }
  }, [messages, userText, responseText, isProcessing]);

  if (!hasContent) {
    return (
      <div className="transcription-container" ref={containerRef}>
        <p className="placeholder">{t.holdToTalk}</p>
      </div>
    );
  }

  return (
    <div className="transcription-container" ref={containerRef}>
      {/* 显示历史消息 */}
      {messages.map((message) => (
        <div
          key={message.id}
          className={`bubble ${message.role === 'user' ? 'user-bubble' : 'assistant-bubble'}`}
        >
          <span className="bubble-label">
            {message.role === 'user' ? t.userLabel : t.assistantLabel}
          </span>
          <p className={`bubble-text ${message.role === 'assistant' ? 'response' : ''}`}>
            {convertText(message.text)}
          </p>
        </div>
      ))}

      {/* 显示当前正在输入的内容 */}
      {userText && (
        <div className="bubble user-bubble">
          <span className="bubble-label">{t.userLabel}</span>
          <p className="bubble-text">{convertText(userText)}</p>
        </div>
      )}

      {isProcessing && !responseText && (
        <div className="bubble assistant-bubble">
          <span className="bubble-label">{t.assistantLabel}</span>
          <p className="bubble-text processing">{t.thinking}</p>
        </div>
      )}

      {responseText && (
        <div className="bubble assistant-bubble">
          <span className="bubble-label">{t.assistantLabel}</span>
          <p className="bubble-text response">{convertText(responseText)}</p>
        </div>
      )}
    </div>
  );
}
