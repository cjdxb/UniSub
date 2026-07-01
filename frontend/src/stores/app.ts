import { defineStore } from 'pinia'
import { ref } from 'vue'
import { setupApi, i18nApi, type LocaleOption } from '@/api'
import { setLocale, type Locale } from '@/i18n'

export type ThemeMode = 'system' | 'light' | 'dark'

function applyTheme(mode: ThemeMode) {
  const root = document.documentElement
  if (mode === 'system') root.removeAttribute('data-theme')
  else root.setAttribute('data-theme', mode)
}

export const useAppStore = defineStore('app', () => {
  const theme = ref<ThemeMode>((localStorage.getItem('unisub-theme') as ThemeMode) || 'system')
  const sidebarCollapsed = ref(localStorage.getItem('unisub-sidebar-collapsed') === '1')
  const initialized = ref<boolean | null>(null)
  const siteName = ref<string>('UniSub')
  const siteSubtitle = ref<string>('订阅转换工具')
  const defaultLocale = ref<string>('zh-CN')
  const supportedLocales = ref<LocaleOption[]>([
    { code: 'zh-CN', nameKey: 'locales.zhCN' },
    { code: 'en', nameKey: 'locales.en' },
  ])
  const ready = ref(false)

  applyTheme(theme.value)

  function setTheme(mode: ThemeMode) {
    theme.value = mode
    localStorage.setItem('unisub-theme', mode)
    applyTheme(mode)
  }

  function toggleSidebar() {
    sidebarCollapsed.value = !sidebarCollapsed.value
    localStorage.setItem('unisub-sidebar-collapsed', sidebarCollapsed.value ? '1' : '0')
  }

  async function fetchSetupStatus() {
    const data = await setupApi.status()
    initialized.value = data.initialized
    return data.initialized
  }

  async function fetchI18nConfig() {
    try {
      const cfg = await i18nApi.config()
      siteName.value = cfg.siteName || 'UniSub'
      siteSubtitle.value = cfg.siteSubtitle || ''
      defaultLocale.value = cfg.defaultLocale
      if (cfg.supportedLocales?.length) supportedLocales.value = cfg.supportedLocales
    } catch {
      // i18n config is best-effort; fall back to defaults.
    }
  }

  /** Apply a backend-provided locale (e.g. from user settings) to the UI. */
  function applyUserLocale(loc?: string | null) {
    if (loc === 'zh-CN' || loc === 'en') setLocale(loc as Locale)
  }

  function setSiteInfo(name: string, subtitle: string) {
    siteName.value = name || 'UniSub'
    siteSubtitle.value = subtitle || ''
  }

  return {
    theme, sidebarCollapsed, initialized, siteName, siteSubtitle, defaultLocale, supportedLocales, ready,
    setTheme, toggleSidebar, fetchSetupStatus, fetchI18nConfig, applyUserLocale, setSiteInfo,
  }
})
