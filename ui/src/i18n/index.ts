// =============================================================================
// CC SSH Plugin - 国际化模块 (i18n/index.ts)
// =============================================================================
// 国际化（i18n）核心模块，支持中/英双语切换。
//
// 语言包:
//   zh.ts - 中文语言包（默认语言）
//   en.ts - 英文语言包
//
// 使用方式:
//   import { t, setLanguage } from "./i18n";
//   setLanguage("en");              // 切换到英文
//   const text = t("app_name");      // 获取翻译后的文本
//
// 类型安全:
//   所有翻译 key 通过 I18nMessages 接口进行类型约束，
//   英文语言包必须实现 I18nMessages 中的所有 key。
// =============================================================================

import zh, { I18nMessages } from "./zh";
import en from "./en";

/** 语言包注册表 */
const messages: Record<string, I18nMessages> = { zh, en };

/** 当前活跃语言 */
let currentLang: string = "zh";

/**
 * 设置当前语言
 * @param lang 语言代码，目前支持 "zh" 和 "en"
 */
export function setLanguage(lang: string) {
  if (messages[lang]) {
    currentLang = lang;
  }
}

/**
 * 获取当前语言代码
 * @returns 当前语言代码字符串
 */
export function getLanguage(): string {
  return currentLang;
}

/**
 * 获取翻译文本
 * 如果当前语言中没有对应 key，回退到中文；如果中文也没有，返回 key 本身。
 * @param key 翻译 key
 * @returns 翻译后的文本
 */
export function t(key: keyof I18nMessages): string {
  return messages[currentLang]?.[key] ?? messages.zh[key] ?? key;
}

export default { setLanguage, getLanguage, t };