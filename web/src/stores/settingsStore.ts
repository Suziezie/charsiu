import { create } from 'zustand';
import type { DialectType } from '../types/messages';

export type LanguageType = 'zh-CN' | 'zh-TW';

interface SettingsState {
  selectedDialect: DialectType;
  autoDetect: boolean;
  language: LanguageType;

  setSelectedDialect: (dialect: DialectType) => void;
  setAutoDetect: (enabled: boolean) => void;
  setLanguage: (language: LanguageType) => void;
}

export const useSettingsStore = create<SettingsState>((set) => ({
  selectedDialect: 'cantonese',
  autoDetect: false,
  language: 'zh-CN',

  setSelectedDialect: (dialect) => set({ selectedDialect: dialect }),
  setAutoDetect: (enabled) => set({ autoDetect: enabled }),
  setLanguage: (language) => set({ language }),
}));
