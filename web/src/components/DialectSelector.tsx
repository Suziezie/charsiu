import { useMemo } from 'react';
import type { DialectType } from '../types/messages';
import { DIALECTS, type DialectInfo } from '../constants/dialects';
import { useSettingsStore } from '../stores/settingsStore';
import { getI18n } from '../constants/i18n';
import './DialectSelector.css';

interface DialectSelectorProps {
  selectedDialect: DialectType;
  onSelect: (dialect: DialectType) => void;
}

export function DialectSelector({ selectedDialect, onSelect }: DialectSelectorProps) {
  const { language } = useSettingsStore();
  const t = useMemo(() => getI18n(language), [language]);

  // 根据语言获取方言显示名称
  const getDialectDisplayName = (dialect: DialectInfo): string => {
    switch (dialect.type) {
      case 'cantonese':
        return t.cantonese;
      case 'taiwanese':
        return t.taiwanese;
      default:
        return dialect.displayName;
    }
  };

  return (
    <div className="dialect-selector">
      <h3 className="dialect-title">{t.selectDialect}</h3>
      <div className="dialect-grid">
        {DIALECTS.map((dialect: DialectInfo) => (
          <button
            key={dialect.type}
            className={`dialect-chip ${selectedDialect === dialect.type ? 'selected' : ''}`}
            onClick={() => onSelect(dialect.type)}
          >
            <span className="dialect-emoji">{dialect.emoji}</span>
            <span className="dialect-name">{getDialectDisplayName(dialect)}</span>
          </button>
        ))}
      </div>
    </div>
  );
}
