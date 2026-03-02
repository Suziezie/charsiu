export const CONFIG = {
  // 后端 WebSocket 地址
  // 开发环境直接连接后端，生产环境使用相对路径
  WS_URL: import.meta.env.DEV 
    ? 'ws://localhost:8000/ws'
    : (location.protocol === 'https:' ? 'wss://' : 'ws://') + location.host + '/ws',
  API_URL: import.meta.env.DEV
    ? 'http://localhost:8000/api'
    : (location.protocol === 'https:' ? 'https://' : 'http://') + location.host + '/api',

  // 录音配置
  AUDIO: {
    SAMPLE_RATE: 16000,
    CHANNELS: 1,
    BITS_PER_SAMPLE: 16,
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
