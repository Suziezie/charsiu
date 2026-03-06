import { DialectType } from '../types/messages.types';

export interface DialectInfo {
  type: DialectType;
  displayName: string;
  description: string;
  emoji: string;
}

export const DIALECTS: DialectInfo[] = [
  {
    type: 'cantonese',
    displayName: '粤语',
    description: '广东、香港地区',
    emoji: '🏮',
  },
  {
    type: 'taiwanese',
    displayName: '台语',
    description: '台湾闽南语',
    emoji: '🍵',
  },
];

export const getDialectInfo = (type: DialectType): DialectInfo => {
  return DIALECTS.find((d) => d.type === type) || DIALECTS[0];
};
