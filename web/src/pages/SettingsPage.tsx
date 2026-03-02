import { useMemo } from 'react';
import { useSettingsStore } from '../stores/settingsStore';
import { DialectSelector } from '../components/DialectSelector';
import { getI18n } from '../constants/i18n';
import './SettingsPage.css';

interface SettingsPageProps {
  onBack: () => void;
}

export function SettingsPage({ onBack }: SettingsPageProps) {
  const { selectedDialect, autoDetect, language, setSelectedDialect, setAutoDetect, setLanguage } =
    useSettingsStore();
  const t = useMemo(() => getI18n(language), [language]);

  return (
    <div className="settings-page">
      {/* Header */}
      <header className="settings-header">
        <button className="back-btn" onClick={onBack}>
          ← {t.back}
        </button>
        <h1 className="settings-title">{t.settings}</h1>
        <div className="back-btn-placeholder" />
      </header>

      <div className="settings-content">
        {/* 语言选择 */}
        <section className="settings-section">
          <h2 className="section-title">{t.language}</h2>
          <div className="language-selector">
            <button
              className={`language-btn ${language === 'zh-CN' ? 'active' : ''}`}
              onClick={() => setLanguage('zh-CN')}
            >
              简体中文
            </button>
            <button
              className={`language-btn ${language === 'zh-TW' ? 'active' : ''}`}
              onClick={() => setLanguage('zh-TW')}
            >
              繁體中文
            </button>
          </div>
        </section>

        {/* 方言选择 */}
        <section className="settings-section">
          <h2 className="section-title">{t.dialectPreference}</h2>
          <DialectSelector
            selectedDialect={selectedDialect}
            onSelect={setSelectedDialect}
          />
        </section>

        {/* 自动检测开关 */}
        <section className="settings-section">
          <div className="settings-row">
            <div className="row-label">
              <span className="row-title">{t.autoDetectDialect}</span>
              <span className="row-description">
                {t.autoDetectDescription}
              </span>
            </div>
            <label className="toggle">
              <input
                type="checkbox"
                checked={autoDetect}
                onChange={(e) => setAutoDetect(e.target.checked)}
              />
              <span className="toggle-slider" />
            </label>
          </div>
        </section>

        {/* 关于 */}
        <section className="settings-section">
          <h2 className="section-title">{t.about}</h2>
          <div className="about-card">
            <h3 className="about-title">{t.appName} {t.appSubtitle}</h3>
            <p className="about-version">{t.version}</p>
            <p className="about-description">
              {t.aboutDescription}
            </p>
          </div>
        </section>
      </div>
    </div>
  );
}
