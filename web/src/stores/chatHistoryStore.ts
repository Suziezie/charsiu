import { create } from 'zustand';
import type { ConversationMessage, DialectType } from '../types/messages';

// 聊天会话记录
export interface ChatSession {
  id: string;
  title: string; // 自动生成的总结标题
  originalFirstMessage?: string; // 存储第一条用户消息，用于重新生成标题
  createdAt: number;
  updatedAt: number;
  messages: ConversationMessage[];
  dialect: DialectType;
}

interface ChatHistoryState {
  // 当前活跃的会话 ID
  activeSessionId: string | null;

  // 所有历史会话
  sessions: ChatSession[];

  // Actions
  createNewSession: (firstMessage?: string, dialect?: DialectType) => string;
  addMessageToCurrentSession: (message: ConversationMessage) => string;
  updateSessionTitle: (sessionId: string, title: string, originalFirstMessage?: string) => void;
  setActiveSession: (sessionId: string | null) => void;
  deleteSession: (sessionId: string) => void;
  clearAllSessions: () => void;
  getSessionById: (sessionId: string) => ChatSession | undefined;
}

// 生成会话标题（基于第一条消息）
function generateSessionTitle(firstMessage: string): string {
  const maxLength = 30;
  if (firstMessage.length <= maxLength) {
    return firstMessage;
  }
  return firstMessage.substring(0, maxLength) + '...';
}

// 从 localStorage 加载数据
function loadFromStorage(): ChatSession[] {
  try {
    const data = localStorage.getItem('chat_sessions');
    return data ? JSON.parse(data) : [];
  } catch (e) {
    console.error('Failed to load chat history:', e);
    return [];
  }
}

// 保存到 localStorage
function saveToStorage(sessions: ChatSession[]) {
  try {
    localStorage.setItem('chat_sessions', JSON.stringify(sessions));
  } catch (e) {
    console.error('Failed to save chat history:', e);
  }
}

export const useChatHistoryStore = create<ChatHistoryState>((set, get) => ({
  activeSessionId: null,
  sessions: loadFromStorage(),

  createNewSession: (firstMessage?: string, dialect: DialectType = 'cantonese') => {
    const sessionId = 'session_' + Date.now().toString(36) + '_' + Math.random().toString(36).slice(2, 8);
    const now = Date.now();

    const newSession: ChatSession = {
      id: sessionId,
      title: firstMessage ? generateSessionTitle(firstMessage) : '新对话',
      originalFirstMessage: firstMessage,
      createdAt: now,
      updatedAt: now,
      messages: [],
      dialect,
    };

    set((state) => {
      const updatedSessions = [newSession, ...state.sessions];
      saveToStorage(updatedSessions);
      return {
        sessions: updatedSessions,
        activeSessionId: sessionId,
      };
    });

    return sessionId;
  },

  addMessageToCurrentSession: (message: ConversationMessage): string => {
    const { activeSessionId, sessions } = get();

    if (!activeSessionId) {
      // 如果没有活跃会话，创建一个新会话
      const firstMessageText = message.role === 'user' ? message.text : '';
      const newSessionId = get().createNewSession(firstMessageText, message.dialect);

      // 添加消息到新会话
      set((state) => {
        const updatedSessions = state.sessions.map(session => {
          if (session.id === newSessionId) {
            return {
              ...session,
              messages: [...session.messages, message],
              updatedAt: Date.now(),
            };
          }
          return session;
        });
        saveToStorage(updatedSessions);
        return { sessions: updatedSessions };
      });
      return newSessionId;
    }

    set((state) => {
      const updatedSessions = state.sessions.map(session => {
        if (session.id === activeSessionId) {
          return {
            ...session,
            messages: [...session.messages, message],
            updatedAt: Date.now(),
          };
        }
        return session;
      });
      saveToStorage(updatedSessions);
      return { sessions: updatedSessions };
    });
    return activeSessionId!;
  },

  updateSessionTitle: (sessionId: string, title: string, originalFirstMessage?: string) => {
    set((state) => {
      const updatedSessions = state.sessions.map(session => {
        if (session.id === sessionId) {
          return {
            ...session,
            title,
            ...(originalFirstMessage && { originalFirstMessage })
          };
        }
        return session;
      });
      saveToStorage(updatedSessions);
      return { sessions: updatedSessions };
    });
  },

  setActiveSession: (sessionId: string | null) => {
    set({ activeSessionId: sessionId });
  },

  deleteSession: (sessionId: string) => {
    set((state) => {
      const updatedSessions = state.sessions.filter(s => s.id !== sessionId);
      saveToStorage(updatedSessions);
      return {
        sessions: updatedSessions,
        activeSessionId: state.activeSessionId === sessionId ? null : state.activeSessionId,
      };
    });
  },

  clearAllSessions: () => {
    set({ sessions: [], activeSessionId: null });
    localStorage.removeItem('chat_sessions');
  },

  getSessionById: (sessionId: string) => {
    return get().sessions.find(s => s.id === sessionId);
  },
}));
