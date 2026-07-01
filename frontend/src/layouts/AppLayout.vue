<script setup lang="ts">
import { computed, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import Icon from '@/components/Icon.vue'
import Brand from '@/components/ui/Brand.vue'
import LangToggle from '@/components/ui/LangToggle.vue'
import DocsModal from '@/components/DocsModal.vue'
import { t } from '@/i18n'
import { useAppStore, type ThemeMode } from '@/stores/app'
import { useAuthStore } from '@/stores/auth'

const route = useRoute()
const router = useRouter()
const app = useAppStore()
const auth = useAuthStore()

const NAV = [
  { id: 'conversions', label: '输出订阅', icon: 'share' },
  { id: 'sources', label: '原始订阅', icon: 'inbox' },
  { id: 'rules', label: '订阅规则', icon: 'rules' },
  { id: 'settings', label: '用户设置', icon: 'sliders' },
]

const titles: Record<string, string> = {
  sources: t('原始订阅'),
  conversions: t('输出订阅'),
  rules: t('订阅规则'),
  settings: t('用户设置'),
  admin: t('管理设置'),
}

const collapsed = computed(() => app.sidebarCollapsed)
const docs = ref(false)

// Active nav group: derive the top-level section from the current route name.
const activeSection = computed(() => {
  const n = (route.name as string) || ''
  if (n.startsWith('conversion')) return 'conversions'
  if (n.startsWith('rule')) return 'rules'
  if (n === 'admin') return 'admin'
  return n
})

const crumb = computed(() => titles[activeSection.value] || t('输出订阅'))

const themeOpts: [ThemeMode, string][] = [
  ['system', 'monitor'],
  ['light', 'sun'],
  ['dark', 'moon'],
]

function go(id: string) {
  router.push({ name: id })
}

async function logout() {
  await auth.logout()
  router.replace({ name: 'login' })
}
</script>

<template>
  <div :style="{ display: 'flex', height: '100%', overflow: 'hidden' }">
    <!-- Sidebar -->
    <aside
      :style="{
        width: collapsed ? 'var(--sidebar-w-collapsed)' : 'var(--sidebar-w)',
        flex: 'none',
        borderRight: '1px solid var(--border)',
        background: 'var(--surface)',
        display: 'flex',
        flexDirection: 'column',
        height: '100%',
        transition: 'width .2s ease',
        overflow: 'hidden',
        position: 'relative',
        zIndex: 30,
      }"
    >
      <div :style="{ padding: collapsed ? '20px 0 14px' : '20px 16px 14px', display: 'flex', alignItems: 'center', justifyContent: 'center' }">
        <Brand :size="34" :compact="collapsed" :show-subtitle="false" />
      </div>

      <nav :style="{ padding: collapsed ? '8px 10px' : '8px 12px', flex: 1, display: 'flex', flexDirection: 'column', gap: '2px' }">
        <button
          v-for="n in NAV"
          :key="n.id"
          class="nav-item"
          :class="{ active: activeSection === n.id }"
          :title="collapsed ? t(n.label) : undefined"
          :style="{ justifyContent: collapsed ? 'center' : 'flex-start', padding: collapsed ? '10px 0' : '9px 12px' }"
          @click="go(n.id)"
        >
          <Icon :name="n.icon" :style="{ width: '17px', height: '17px', flex: 'none' }" />
          <span v-if="!collapsed">{{ t(n.label) }}</span>
        </button>

        <div :style="{ height: '1px', background: 'var(--border)', margin: collapsed ? '10px 6px' : '10px 8px' }" />
        <div
          v-if="!collapsed"
          :style="{ fontSize: '11px', fontWeight: 600, color: 'var(--text-tertiary)', padding: '4px 12px 6px', letterSpacing: '0.03em' }"
        >
          {{ t('管理') }}
        </div>
        <button
          v-if="auth.isAdmin"
          class="nav-item"
          :class="{ active: activeSection === 'admin' }"
          :title="collapsed ? t('管理设置') : undefined"
          :style="{ justifyContent: collapsed ? 'center' : 'flex-start', padding: collapsed ? '10px 0' : '9px 12px' }"
          @click="go('admin')"
        >
          <Icon name="shield" :style="{ width: '17px', height: '17px', flex: 'none' }" />
          <span v-if="!collapsed">{{ t('管理设置') }}</span>
        </button>
      </nav>

      <div
        class="sidebar-footer"
        :style="{ padding: collapsed ? '22px 10px 12px' : '22px 14px 14px', borderTop: '1px solid var(--border)', display: 'flex', flexDirection: 'column', gap: '6px' }"
      >
        <button
          class="sidebar-toggle"
          :class="{ collapsed }"
          :title="collapsed ? t('展开侧边栏') : t('收起侧边栏')"
          :aria-label="collapsed ? t('展开侧边栏') : t('收起侧边栏')"
          @click="app.toggleSidebar()"
        >
          <Icon :name="collapsed ? 'chevRight' : 'chevLeft'" />
        </button>

        <div v-if="!collapsed" class="row gap-10" :style="{ padding: '6px 8px' }">
          <div :style="{ width: '32px', height: '32px', borderRadius: '50%', background: 'var(--surface-3)', display: 'grid', placeItems: 'center', flex: 'none', color: 'var(--text-secondary)' }">
            <Icon name="user" :style="{ width: '16px', height: '16px' }" />
          </div>
          <div class="stack grow" :style="{ minWidth: 0 }">
            <span :style="{ fontSize: '13px', fontWeight: 600 }">{{ auth.user?.username }}</span>
            <span class="faint" :style="{ fontSize: '11px' }">{{ auth.isAdmin ? t('管理员') : auth.user?.role }}</span>
          </div>
          <button class="icon-action" :title="t('退出登录')" @click="logout"><Icon name="logout" /></button>
        </div>
        <button
          v-else
          class="icon-action"
          :title="auth.user?.username + ' · ' + t('退出登录')"
          :style="{ width: '100%', display: 'grid', placeItems: 'center', height: '40px' }"
          @click="logout"
        >
          <div :style="{ width: '32px', height: '32px', borderRadius: '50%', background: 'var(--surface-3)', display: 'grid', placeItems: 'center', color: 'var(--text-secondary)' }">
            <Icon name="user" :style="{ width: '16px', height: '16px' }" />
          </div>
        </button>
      </div>
    </aside>

    <!-- Main -->
    <div :style="{ flex: 1, display: 'flex', flexDirection: 'column', minWidth: 0, overflow: 'hidden' }">
      <header
        :style="{
          height: 'var(--topbar-h)',
          flex: 'none',
          borderBottom: '1px solid var(--border)',
          background: 'var(--surface)',
          display: 'flex',
          alignItems: 'center',
          justifyContent: 'space-between',
          padding: '0 24px',
          position: 'sticky',
          top: 0,
          zIndex: 20,
        }"
      >
        <div class="row gap-8" :style="{ fontSize: '13px', color: 'var(--text-tertiary)' }">
          <Icon name="globe" :style="{ width: '15px', height: '15px' }" />
          <span :style="{ fontWeight: 500 }">{{ app.siteName }}</span>
          <Icon name="chevRight" :style="{ width: '14px', height: '14px' }" />
          <span :style="{ color: 'var(--text-secondary)', fontWeight: 540 }">{{ crumb }}</span>
        </div>
        <div class="row gap-12">
          <button class="btn btn-ghost btn-sm" @click="docs = true">
            <Icon name="fileCode" /><span>{{ t('客户端接入') }}</span>
          </button>
          <div class="segmented" :title="t('主题：跟随系统 / 浅色 / 深色')">
            <button
              v-for="[mode, ic] in themeOpts"
              :key="mode"
              :class="{ active: app.theme === mode }"
              :aria-label="mode"
              @click="app.setTheme(mode)"
            >
              <Icon :name="ic" />
            </button>
          </div>
          <LangToggle />
        </div>
      </header>

      <main :style="{ flex: 1, overflow: 'auto' }">
        <router-view />
      </main>
    </div>

    <DocsModal v-if="docs" @close="docs = false" />
  </div>
</template>

<style scoped>
.nav-item {
  display: flex;
  align-items: center;
  gap: 11px;
  border-radius: var(--r);
  border: none;
  background: transparent;
  color: var(--text-secondary);
  font-size: 13.5px;
  font-weight: 500;
  cursor: pointer;
  transition: background 0.14s ease, color 0.14s ease;
  text-align: left;
  width: 100%;
}
.nav-item:hover {
  background: var(--surface-2);
  color: var(--text);
}
.nav-item.active {
  background: var(--accent-soft);
  color: var(--accent-text);
  font-weight: 600;
}

.sidebar-footer {
  position: relative;
}

.sidebar-toggle {
  position: absolute;
  top: -15px;
  right: 13px;
  display: grid;
  place-items: center;
  width: 30px;
  height: 30px;
  border: 1px solid var(--border);
  border-radius: var(--r-sm);
  background: var(--surface);
  color: var(--text-tertiary);
  box-shadow: var(--shadow-xs);
  cursor: pointer;
  transition: background .14s ease, border-color .14s ease, color .14s ease, box-shadow .14s ease, transform .14s ease;
}

.sidebar-toggle.collapsed {
  right: 18px;
}

.sidebar-toggle:hover {
  background: var(--surface-2);
  border-color: var(--border-strong);
  color: var(--text);
  box-shadow: var(--shadow-sm);
}

.sidebar-toggle:active {
  transform: translateY(0.5px);
}

.sidebar-toggle:focus-visible {
  outline: none;
  box-shadow: var(--ring);
}

.sidebar-toggle .ic {
  width: 15px;
  height: 15px;
}
</style>
