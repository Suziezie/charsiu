import { create } from 'zustand';
import type {
  ConversationMessage,
  DialectType,
  RecordingState,
} from '../types/messages';

interface ConversationState {
  // 会话
  sessionId: string | null;
  currentDialect: DialectType;

  // 对话
  messages: ConversationMessage[];

  // 状态
  recordingState: RecordingState;
  currentTranscription: string | null;
  currentResponse: string | null;
  error: string | null;

  // Actions
  setSessionId: (id: string) => void;
  setDialect: (dialect: DialectType) => void;
  setRecordingState: (state: RecordingState) => void;
  setTranscription: (text: string | null) => void;
  setResponse: (text: string | null) => void;
  appendResponse: (chunk: string) => void;
  addMessage: (message: ConversationMessage) => void;
  setError: (error: string | null) => void;
  reset: () => void;
}

export const useConversationStore = create<ConversationState>((set) => ({
  sessionId: null,
  currentDialect: 'cantonese',
  messages: [],
  recordingState: 'idle',
  currentTranscription: null,
  currentResponse: null,
  error: null,

  setSessionId: (id) => set({ sessionId: id }),
  setDialect: (dialect) => set({ currentDialect: dialect }),
  setRecordingState: (state) => set({ recordingState: state }),
  setTranscription: (text) => set({ currentTranscription: text }),
  setResponse: (text) => set({ currentResponse: text }),
  appendResponse: (chunk) =>
    set((state) => ({
      currentResponse: (state.currentResponse || '') + chunk,
    })),
  addMessage: (message) =>
    set((state) => ({ messages: [...state.messages, message] })),
  setError: (error) =>
    set({ error, recordingState: error ? 'error' : 'idle' }),
  reset: () =>
    set({
      messages: [],
      recordingState: 'idle',
      currentTranscription: null,
      currentResponse: null,
      error: null,
    }),
}));
