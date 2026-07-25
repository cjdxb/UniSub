import { createRouter, createWebHistory, type RouteRecordRaw } from 'vue-router'
import { useAuthStore } from '@/stores/auth'
import { useAppStore } from '@/stores/app'

const routes: RouteRecordRaw[] = [
  { path: '/', redirect: '/app/conversions' },
  { path: '/login', name: 'login', component: () => import('@/pages/LoginPage.vue'), meta: { public: true } },
  {
    path: '/app',
    component: () => import('@/layouts/AppLayout.vue'),
    meta: { requiresAuth: true },
    children: [
      { path: '', redirect: '/app/conversions' },
      { path: 'sources', name: 'sources', component: () => import('@/pages/SourcesPage.vue') },
      { path: 'conversions', name: 'conversions', component: () => import('@/pages/ConversionsPage.vue') },
      { path: 'conversions/new', name: 'conversion-new', component: () => import('@/pages/NewConversionPage.vue') },
      { path: 'conversions/:id', name: 'conversion-detail', component: () => import('@/pages/ConversionDetailPage.vue') },
      { path: 'rules', name: 'rules', component: () => import('@/pages/RulesPage.vue') },
      { path: 'rules/new', name: 'rule-new', component: () => import('@/pages/RuleEditorPage.vue') },
      { path: 'rules/:id/edit', name: 'rule-edit', component: () => import('@/pages/RuleEditorPage.vue') },
      { path: 'settings', name: 'settings', component: () => import('@/pages/SettingsPage.vue') },
      { path: 'admin', name: 'admin', component: () => import('@/pages/AdminPage.vue'), meta: { admin: true } },
    ],
  },
  { path: '/:pathMatch(.*)*', redirect: '/app/conversions' },
]

export const router = createRouter({
  history: createWebHistory(),
  routes,
})

let bootstrapped = false

router.beforeEach(async (to) => {
  const app = useAppStore()
  const auth = useAuthStore()
  let bootstrappedThisNavigation = false

  // One-time bootstrap: setup status, i18n config, current user.
  if (!bootstrapped) {
    await Promise.all([app.fetchSetupStatus().catch(() => null), app.fetchI18nConfig()])
    await auth.fetchMe().catch(() => null)
    bootstrapped = true
    bootstrappedThisNavigation = true
    app.ready = true
  }

  // Not initialized → the system must be initialized by the administrator via
  // the `uv run flask --app run init-admin` CLI command. Keep the user on the
  // login page, which shows a notice explaining this; no in-app setup flow exists.
  if (app.initialized === false) {
    return to.name === 'login' ? true : { name: 'login' }
  }

  const requiresAuth = to.matched.some((record) => record.meta.requiresAuth)
  const isPublic = to.matched.some((record) => record.meta.public)
  const isAdminRoute = to.matched.some((record) => record.meta.admin)

  // Authenticated user visiting login → go to app.
  if (to.name === 'login') return auth.isAuthenticated ? { name: 'conversions' } : true

  // Protected routes require authentication.
  if (requiresAuth && !bootstrappedThisNavigation && (auth.isAuthenticated || !auth.loaded)) {
    await auth.fetchMe()
  }

  if ((requiresAuth || !isPublic) && !auth.isAuthenticated) {
    return { name: 'login', query: to.fullPath !== '/' ? { redirect: to.fullPath } : undefined }
  }

  // Admin-only routes.
  if (isAdminRoute && !auth.isAdmin) return { name: 'conversions' }

  return true
})
