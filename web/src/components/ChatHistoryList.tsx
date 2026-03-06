import { useChatHistoryStore } from '../stores/chatHistoryStore';
import { useSettingsStore } from '../stores/settingsStore';
import { getI18n } from '../constants/i18n';
import { useMemo } from 'react';
import * as OpenCC from 'opencc-js';
import './ChatHistoryList.css';

interface ChatHistoryListProps {
  onSelectSession: (sessionId: string) => void;
  activeSessionId: string | null;
}

// 创建简繁转换器
const s2tConverter = OpenCC.Converter({ from: 'cn', to: 'tw' });
const t2sConverter = OpenCC.Converter({ from: 'tw', to: 'cn' });

// 简繁转换函数
const convertChinese = (text: string, targetLanguage: string): string => {
  if (targetLanguage === 'zh-TW') {
    // 转为繁体
    return s2tConverter(text);
  } else {
    // 转为简体
    return t2sConverter(text);
  }
};

// 生成动态标题（根据语言）
const generateDynamicTitle = (
  firstMessage: string | undefined,
  storedTitle: string,
  language: string
): string => {
  // 如果没有原始消息（旧数据），使用存储的标题
  if (!firstMessage) {
    // 如果存储的标题是默认标题（简体或繁体），根据当前语言返回
    if (storedTitle === '新对话' || storedTitle === '新對話') {
      return language === 'zh-TW' ? '新對話' : '新对话';
    }
    return storedTitle;
  }

  // 有原始消息，根据语言进行简繁转换
  const convertedMessage = convertChinese(firstMessage, language);
  const maxLength = 20;
  if (convertedMessage.length <= maxLength) {
    return convertedMessage;
  }
  return convertedMessage.substring(0, maxLength) + '...';
};

export function ChatHistoryList({ onSelectSession, activeSessionId }: ChatHistoryListProps) {
  const { sessions, deleteSession } = useChatHistoryStore();
  const { language } = useSettingsStore();
  const t = useMemo(() => getI18n(language), [language]);

  const handleDelete = (e: React.MouseEvent, sessionId: string) => {
    e.stopPropagation();
    if (confirm(t.confirmDeleteChat)) {
      deleteSession(sessionId);
    }
  };

  return (
    <div className="chat-history-list">
      {sessions.length === 0 ? (
        <div className="empty-history">
          <p>{t.noChatHistory}</p>
          <p className="empty-hint">{t.startNewChatHint}</p>
        </div>
      ) : (
        sessions.map((session) => {
          const isActive = activeSessionId === session.id;
          // 根据语言动态生成标题
          const displayTitle = generateDynamicTitle(session.originalFirstMessage, session.title, language);

          return (
            <div
              key={session.id}
              className={`history-item ${isActive ? 'active' : ''}`}
              onClick={() => onSelectSession(session.id)}
            >
              <div className="history-header">
                <div className="history-title">{displayTitle}</div>
                <button
                  className="delete-btn"
                  onClick={(e) => handleDelete(e, session.id)}
                  title={t.delete}
                >
                  🗑️
                </button>
              </div>
            </div>
          );
        })
      )}
    </div>
  );
}
