import type { DialectType } from '../types/messages';

export interface DialectInfo {
  type: DialectType;
  displayName: string;
  description: string;
  emoji: string;
}

export const DIALECTS: DialectInfo[] = [
  {
    type: 'cantonese',
    displayName: '粵語',
    description: '廣東、香港地區',
    emoji: '🏮',
  },
  {
    type: 'taiwanese',
    displayName: '台語',
    description: '台灣閩南語',
    emoji: '🏯',
  },
];

export const getDialectInfo = (type: DialectType): DialectInfo => {
  return DIALECTS.find((d) => d.type === type) || DIALECTS[0];
};
