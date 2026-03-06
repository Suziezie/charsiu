import { useState } from 'react';
import { getI18n } from '../constants/i18n';
import { useSettingsStore } from '../stores/settingsStore';
import './WelcomePage.css';

interface WelcomePageProps {
  onStart: () => void;
}

export function WelcomePage({ onStart }: WelcomePageProps) {
  const { language } = useSettingsStore();
  const t = getI18n(language);
  const [isStarting, setIsStarting] = useState(false);

  const handleStart = async () => {
    setIsStarting(true);
    // 用户点击后解锁音频播放
    // 播放一个静音音频来解锁 AudioContext
    try {
      const audioContext = new AudioContext();
      const buffer = audioContext.createBuffer(1, 1, 22050);
      const source = audioContext.createBufferSource();
      source.buffer = buffer;
      source.connect(audioContext.destination);
      source.start(0);
      await audioContext.close();
    } catch (e) {
      console.log('[Welcome] Audio unlock:', e);
    }

    // 短暂延迟后进入主页面
    setTimeout(() => {
      onStart();
    }, 100);
  };

  return (
    <div className="welcome-page">
      <div className="welcome-content">
        <div className="welcome-icon">🍖</div>
        <h1 className="welcome-title">{t.appName}</h1>
        <p className="welcome-subtitle">Char Siu</p>
        <p className="welcome-description">
          {language === 'zh-TW'
            ? '粵語、閩南語語音助手'
            : '粤语、闽南语语音助手'}
        </p>
        <button
          className="welcome-start-btn"
          onClick={handleStart}
          disabled={isStarting}
        >
          {isStarting
            ? (language === 'zh-TW' ? '載入中...' : '加载中...')
            : (language === 'zh-TW' ? '點擊開始' : '点击开始')}
        </button>
      </div>
    </div>
  );
}
