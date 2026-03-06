// 国际化配置

export type LanguageType = 'zh-CN' | 'zh-TW';

export interface I18nMessages {
  // 通用
  appName: string;
  back: string;
  home: string;
  welcomeMessage: string;

  // 主页
  selectDialect: string;
  tapToTalk: string;

  // 录音状态
  recording: string;
  processing: string;
  playing: string;
  holdToTalk: string;
  thinking: string;

  // 设置
  settings: string;
  language: string;
  dialectPreference: string;
  autoDetectDialect: string;
  autoDetectDescription: string;
  about: string;
  appSubtitle: string;
  version: string;
  aboutDescription: string;

  // 语言选项
  simplifiedChinese: string;
  traditionalChinese: string;

  // 方言
  cantonese: string;
  taiwanese: string;

  // 错误
  micPermissionError: string;
  recordingError: string;
  connectionError: string;

  // 对话标签
  userLabel: string;
  assistantLabel: string;

  // 操作按钮
  delete: string;

  // 聊天记录
  chatHistory: string;
  noChatHistory: string;
  startNewChatHint: string;
  confirmDeleteChat: string;
}

const zhCN: I18nMessages = {
  // 通用
  appName: '叉烧',
  back: '返回',
  home: '主页',
  welcomeMessage: '欢迎与叉烧对话',

  // 主页
  selectDialect: '选择方言',
  tapToTalk: '按住说话',

  // 录音状态
  recording: '录音中...',
  processing: '处理中...',
  playing: '播放中...',
  holdToTalk: '按住说话，开始与叉烧对话',
  thinking: '思考中...',

  // 设置
  settings: '设置',
  language: '界面语言',
  dialectPreference: '方言偏好',
  autoDetectDialect: '自动检测方言',
  autoDetectDescription: '根据语音自动识别方言类型',
  about: '关于',
  appSubtitle: '语音助手',
  version: '版本 1.0.0',
  aboutDescription: '叉烧是一款支持多方言的语音助手应用，让您用熟悉的方言与AI对话。',

  // 语言选项
  simplifiedChinese: '简体中文',
  traditionalChinese: '繁體中文',

  // 方言
  cantonese: '粤语',
  taiwanese: '台语',

  // 错误
  micPermissionError: '无法启动录音，请检查麦克风权限',
  recordingError: '录音失败，请重试',
  connectionError: '连接失败，请检查网络',

  // 对话标签
  userLabel: '我',
  assistantLabel: '叉烧',

  // 操作按钮
  delete: '删除',

  // 聊天记录
  chatHistory: '聊天记录',
  noChatHistory: '暂无聊天记录',
  startNewChatHint: '开始新的对话后，这里会显示聊天历史',
  confirmDeleteChat: '确定要删除这条聊天记录吗？',
};

const zhTW: I18nMessages = {
  // 通用
  appName: '叉燒',
  back: '返回',
  home: '主頁',
  welcomeMessage: '歡迎與叉燒對話',

  // 主页
  selectDialect: '選擇方言',
  tapToTalk: '按住說話',

  // 录音状态
  recording: '錄音中...',
  processing: '處理中...',
  playing: '播放中...',
  holdToTalk: '按住說話，開始與叉燒對話',
  thinking: '思考中...',

  // 设置
  settings: '設定',
  language: '介面語言',
  dialectPreference: '方言偏好',
  autoDetectDialect: '自動檢測方言',
  autoDetectDescription: '根據語音自動識別方言類型',
  about: '關於',
  appSubtitle: '語音助手',
  version: '版本 1.0.0',
  aboutDescription: '叉燒是一款支援多方言的語音助手應用，讓您用熟悉的方言與AI對話。',

  // 语言选项
  simplifiedChinese: '简体中文',
  traditionalChinese: '繁體中文',

  // 方言
  cantonese: '粵語',
  taiwanese: '台語',

  // 错误
  micPermissionError: '無法啟動錄音，請檢查麥克風權限',
  recordingError: '錄音失敗，請重試',
  connectionError: '連線失敗，請檢查網路',

  // 对话标签
  userLabel: '我',
  assistantLabel: '叉燒',

  // 操作按钮
  delete: '刪除',

  // 聊天记录
  chatHistory: '聊天記錄',
  noChatHistory: '暫無聊天記錄',
  startNewChatHint: '開始新的對話後，這裡會顯示聊天歷史',
  confirmDeleteChat: '確定要刪除這條聊天記錄嗎？',
};

export function getI18n(language: LanguageType): I18nMessages {
  return language === 'zh-TW' ? zhTW : zhCN;
}

export default {
  getI18n,
  zhCN,
  zhTW,
};
