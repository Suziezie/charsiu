export type DialectType =
  | 'cantonese'
  | 'taiwanese';

export type RecordingState = 'idle' | 'recording' | 'processing' | 'playing' | 'error';

// ==================== 客户端 → 服务器 ====================

export interface InitMessage {
  type: 'init';
  session_id: string;
  dialect: DialectType;
}

export interface StartRecordingMessage {
  type: 'start_recording';
  session_id: string;
  timestamp: number;
}

export interface AudioChunkMessage {
  type: 'audio_chunk';
  session_id: string;
  sequence: number;
  audio_data: string; // base64
  format: string;
}

export interface StopRecordingMessage {
  type: 'stop_recording';
  session_id: string;
  timestamp: number;
}

export interface CancelMessage {
  type: 'cancel';
  session_id: string;
}

export interface SetDialectMessage {
  type: 'set_dialect';
  session_id: string;
  dialect: DialectType;
}

export type ClientMessage =
  | InitMessage
  | StartRecordingMessage
  | AudioChunkMessage
  | StopRecordingMessage
  | CancelMessage
  | SetDialectMessage;

// ==================== 服务器 → 客户端 ====================

export interface RecordingStartedMessage {
  type: 'recording_started';
  session_id: string;
  status: string;
}

export interface TranscriptionProgressMessage {
  type: 'transcription_progress';
  session_id: string;
  partial_text: string;
}

export interface TranscriptionCompleteMessage {
  type: 'transcription_complete';
  session_id: string;
  text: string;
  dialect: DialectType;
  confidence: number;
}

export interface LLMResponseMessage {
  type: 'llm_response';
  session_id: string;
  text: string;
  dialect: DialectType;
}

export interface LLMChunkMessage {
  type: 'llm_chunk';
  session_id: string;
  chunk: string;
  done: boolean;
}

export interface AudioResponseMessage {
  type: 'audio_response';
  session_id: string;
  audio_data: string;     // base64
  audio_format: string;
  duration_ms: number;
  text: string;
}

export interface ErrorMessage {
  type: 'error';
  session_id: string | null;
  error_code: string;
  message: string;
}

export interface GreetingMessage {
  type: 'greeting';
  session_id: string;
  text: string;
  dialect: DialectType;
  audio_data?: string;
  audio_format?: string;
  duration_ms?: number;
}

export type ServerMessage =
  | RecordingStartedMessage
  | TranscriptionProgressMessage
  | TranscriptionCompleteMessage
  | LLMResponseMessage
  | LLMChunkMessage
  | AudioResponseMessage
  | GreetingMessage
  | ErrorMessage;

// ==================== 对话消息 ====================

export interface ConversationMessage {
  id: string;
  role: 'user' | 'assistant';
  text: string;
  dialect: DialectType;
  audioData?: string;
  timestamp: number;
}
