export const CONFIG = {
  // 后端 WebSocket 地址 (生产环境使用相对路径，通过Nginx反向代理)
  WS_URL: (location.protocol === 'https:' ? 'wss://' : 'ws://') + location.host + '/ws',
  API_URL: (location.protocol === 'https:' ? 'https://' : 'http://') + location.host + '/api',

  // 录音配置
  AUDIO: {
    SAMPLE_RATE: 16000,
    CHANNELS: 1,
    BITS_PER_SAMPLE: 16,
    MIN_RECORDING_MS: 500,
    MAX_RECORDING_MS: 60000,
    HIGH_PASS_FREQUENCY: 80,       // 高通滤波截止频率 (Hz)
    NOISE_GATE_THRESHOLD: 0.01,    // Noise gate RMS 阈值
    VOLUME_SMOOTHING: 0.3,         // 音量平滑系数 (EMA)
  },

  // WebSocket 重连配置
  WS_RECONNECT: {
    INITIAL_DELAY_MS: 1000,
    MAX_DELAY_MS: 30000,
    MAX_RETRIES: 5,
  },
};
