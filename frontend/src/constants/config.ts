import { Platform } from 'react-native';

const DEV_HOST = Platform.OS === 'android' ? '10.0.2.2' : '127.0.0.1';

export const CONFIG = {
  WS_URL: `ws://${DEV_HOST}:8000/ws`,
  API_URL: `http://${DEV_HOST}:8000`,

  // 录音配置
  AUDIO: {
    SAMPLE_RATE: 16000,
    CHANNELS: 1,
    BITS_PER_SAMPLE: 16,
    CHUNK_DURATION_MS: 160,
    MIN_RECORDING_MS: 500,
    MAX_RECORDING_MS: 60000,
  },

  // WebSocket 重连配置
  WS_RECONNECT: {
    INITIAL_DELAY_MS: 1000,
    MAX_DELAY_MS: 30000,
    MAX_RETRIES: 5,
  },
};
