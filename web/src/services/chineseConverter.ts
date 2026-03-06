import * as OpenCC from 'opencc-js';

// 创建转换器实例
const converter = {
  s2t: OpenCC.Converter({ from: 'cn', to: 'tw' }),
  t2s: OpenCC.Converter({ from: 'tw', to: 'cn' }),
};

/**
 * 将简体中文转换为繁体中文
 */
export function toTraditional(text: string): string {
  if (!text || typeof text !== 'string') return '';
  return converter.s2t(text);
}

/**
 * 将繁体中文转换为简体中文
 */
export function toSimplified(text: string): string {
  if (!text || typeof text !== 'string') return '';
  return converter.t2s(text);
}

/**
 * 根据语言设置转换文本
 * @param text 原文本
 * @param language 目标语言 'zh-CN' | 'zh-TW'
 */
export function convertByLanguage(text: string, language: 'zh-CN' | 'zh-TW'): string {
  if (!text || typeof text !== 'string') return '';
  if (language === 'zh-TW') {
    return toTraditional(text);
  }
  return toSimplified(text);
}
