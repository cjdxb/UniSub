import { ref, computed, type App } from 'vue'
import { DICT, ERRORS } from './messages'

export type Locale = 'zh-CN' | 'en'

const STORAGE_KEY = 'unisub-lang'

function detectInitial(): Locale {
  const saved = localStorage.getItem(STORAGE_KEY)
  if (saved === 'zh-CN' || saved === 'en') return saved
  const nav = (navigator.language || 'zh-CN').toLowerCase()
  return nav.startsWith('zh') ? 'zh-CN' : 'en'
}

// Reactive current locale (single source of truth across the app).
export const locale = ref<Locale>(detectInitial())
const isZh = computed(() => locale.value.startsWith('zh'))

export function setLocale(l: Locale) {
  if (l !== 'zh-CN' && l !== 'en') return
  locale.value = l
  localStorage.setItem(STORAGE_KEY, l)
  document.documentElement.setAttribute('lang', l)
}
document.documentElement.setAttribute('lang', locale.value)

/** Translate a Chinese source string. zh-CN returns it as-is; en looks it up. */
export function t(zh: string): string {
  if (isZh.value) return zh
  return zh in DICT ? DICT[zh] : zh
}

/** Translate + interpolate: tf('展开剩余 {n} 个', { n: 5 }). */
export function tf(zh: string, params?: Record<string, string | number>): string {
  let s = t(zh)
  if (params) for (const k in params) s = s.split('{' + k + '}').join(String(params[k]))
  return s
}

/** Render a backend error code to a friendly message in the current language. */
export function errorText(code?: string | null, fallback?: string): string {
  if (code && ERRORS[code]) return isZh.value ? ERRORS[code].zh : ERRORS[code].en
  if (fallback) return fallback
  return isZh.value ? '操作失败，请稍后重试。' : 'Something went wrong. Please try again.'
}

// Composable for use inside <script setup>.
export function useI18n() {
  return { locale, setLocale, t, tf, errorText, isZh }
}

// Plugin exposing $t / $tf globally for templates.
export const i18n = {
  install(app: App) {
    app.config.globalProperties.$t = t
    app.config.globalProperties.$tf = tf
  },
}

declare module 'vue' {
  interface ComponentCustomProperties {
    $t: typeof t
    $tf: typeof tf
  }
}
