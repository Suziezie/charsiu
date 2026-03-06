import { create } from 'zustand';
import { DialectType } from '../types/messages.types';

interface SettingsState {
  selectedDialect: DialectType;
  autoDetect: boolean;

  setSelectedDialect: (dialect: DialectType) => void;
  setAutoDetect: (enabled: boolean) => void;
}

export const useSettingsStore = create<SettingsState>((set) => ({
  selectedDialect: 'cantonese',
  autoDetect: false,

  setSelectedDialect: (dialect) => set({ selectedDialect: dialect }),
  setAutoDetect: (enabled) => set({ autoDetect: enabled }),
}));
