import { api, type Paginated } from './client'
import type {
  AdminConversion,
  Conversion,
  ContentWithMeta,
  ConversionLog,
  CreateConversionResult,
  I18nConfig,
  OutputFormat,
  Rule,
  RuleValidationResult,
  RefreshSourceResult,
  SourceSubscription,
  SubscriptionLink,
  SystemSettings,
  User,
  UserSettings,
} from './types'

export * from './types'
export { ApiError, onUnauthorized } from './client'

/* ---------- i18n ---------- */
export const i18nApi = {
  config: () => api.get<I18nConfig>('/api/i18n/config'),
}

/* ---------- auth ---------- */
export const authApi = {
  login: (username: string, password: string) =>
    api.post<User>('/api/auth/login', { username, password }),
  logout: () => api.post<Record<string, never>>('/api/auth/logout'),
  me: () => api.get<User>('/api/auth/me'),
}

/* ---------- setup ---------- */
// Initialization is performed via `uv run flask --app run init-admin`
// CLI command at deploy time; the frontend only reads the status.
export const setupApi = {
  status: () => api.get<{ initialized: boolean }>('/api/setup/status'),
}

/* ---------- source subscriptions ---------- */
export interface SourcePayload {
  name: string
  url?: string
  userAgent?: string | null
  nodeCacheTtlSeconds: number
}
export const sourcesApi = {
  list: (page = 1, pageSize = 100) =>
    api.get<Paginated<SourceSubscription>>('/api/source-subscriptions', { params: { page, pageSize } }),
  get: (id: string) => api.get<SourceSubscription>(`/api/source-subscriptions/${id}`),
  create: (payload: SourcePayload) => api.post<SourceSubscription>('/api/source-subscriptions', payload),
  update: (id: string, payload: SourcePayload) =>
    api.put<SourceSubscription>(`/api/source-subscriptions/${id}`, payload),
  remove: (id: string) => api.delete<Record<string, never>>(`/api/source-subscriptions/${id}`),
  refresh: (id: string) =>
    api.post<RefreshSourceResult>(`/api/source-subscriptions/${id}/refresh`),
}

/* ---------- conversions (output subscriptions) ---------- */
export interface CreateConversionPayload {
  name: string
  sourceIds: string[]
  ruleId?: string | null
  autoRenameNodes: boolean
  outputFormat: OutputFormat
  tokenDays?: number | null
}
export const conversionsApi = {
  list: (page = 1, pageSize = 100) =>
    api.get<Paginated<Conversion>>('/api/conversions', { params: { page, pageSize } }),
  get: (id: string) => api.get<Conversion>(`/api/conversions/${id}`),
  create: (payload: CreateConversionPayload) => api.post<CreateConversionResult>('/api/conversions', payload),
  update: (id: string, payload: Partial<CreateConversionPayload> & { refreshNow?: boolean }) =>
    api.put<{ id: string; refreshed: boolean }>(`/api/conversions/${id}`, payload),
  remove: (id: string) => api.delete<Record<string, never>>(`/api/conversions/${id}`),
  refresh: (id: string) =>
    api.post<{ nodeCount: number; sampleNodeNames: string[]; lastSuccessAt: string }>(
      `/api/conversions/${id}/refresh`,
    ),
  preview: (id: string) =>
    api.get<{ content: string; outputFormat: OutputFormat }>(
      `/api/conversions/${id}/preview`,
    ),
  downloadUrl: (id: string) => `/api/conversions/${id}/download`,
  subscriptionLink: (id: string) => api.get<SubscriptionLink>(`/api/conversions/${id}/subscription-link`),
  rotateToken: (id: string, tokenDays?: number | null) =>
    api.post<SubscriptionLink & { tokenExpiresAt: string | null; tokenRotatedAt: string }>(
      `/api/conversions/${id}/rotate-token`,
      { tokenDays },
    ),
  setTokenExpiration: (id: string, tokenDays: number | null) =>
    api.put<{ tokenExpiresAt: string | null; tokenStatus: string }>(
      `/api/conversions/${id}/token-expiration`,
      { tokenDays },
    ),
  logs: (id: string, page = 1, pageSize = 50) =>
    api.get<Paginated<ConversionLog>>(`/api/conversions/${id}/logs`, { params: { page, pageSize } }),
}

/* ---------- rules ---------- */
export const rulesApi = {
  list: () => api.get<{ items: Rule[] }>('/api/rules'),
  getDefault: () => api.get<Rule>('/api/rules/default'),
  get: (id: string) => api.get<Rule>(`/api/rules/${id}`),
  create: (name: string, content: string) => api.post<Rule>('/api/rules', { name, content }),
  update: (id: string, name: string, content: string) => api.put<Rule>(`/api/rules/${id}`, { name, content }),
  remove: (id: string) => api.delete<Record<string, never>>(`/api/rules/${id}`),
  validate: (content: string, id?: string) =>
    api.post<RuleValidationResult>(id ? `/api/rules/${id}/validate` : '/api/rules/validate', { content }),
  preview: (content: string, id?: string) =>
    api.post<{ yaml: string }>(id ? `/api/rules/${id}/preview` : '/api/rules/preview', { content }),
  copyDefault: (name: string) => api.post<Rule>('/api/rules/copy-default', { name }),
}

/* ---------- user settings ---------- */
export const userSettingsApi = {
  get: () => api.get<UserSettings>('/api/user/settings'),
  update: (payload: UserSettings) => api.put<Record<string, never>>('/api/user/settings', payload),
}

/* ---------- admin ---------- */
export const adminApi = {
  getSystemRules: () => api.get<ContentWithMeta>('/api/admin/system-rules'),
  updateSystemRules: (content: string) => api.put<Record<string, never>>('/api/admin/system-rules', { content }),
  validateSystemRules: (content: string) =>
    api.post<RuleValidationResult>('/api/admin/system-rules/validate', { content }),
  previewSystemRules: (content: string) => api.post<{ yaml: string }>('/api/admin/system-rules/preview', { content }),

  getTemplate: (outputFormat: OutputFormat) =>
    api.get<ContentWithMeta>('/api/admin/template', { params: { platform: outputFormat } }),
  updateTemplate: (content: string, outputFormat: OutputFormat) =>
    api.put<Record<string, never>>('/api/admin/template', { content, outputFormat }),
  validateTemplate: (content: string, outputFormat: OutputFormat) =>
    api.post<RuleValidationResult>('/api/admin/template/validate', { content, outputFormat }),
  previewTemplate: (content: string, outputFormat: OutputFormat) =>
    api.post<{ content: string; outputFormat: OutputFormat }>(
      '/api/admin/template/preview',
      { content, outputFormat },
    ),

  getSettings: () => api.get<SystemSettings>('/api/admin/settings'),
  updateSettings: (payload: SystemSettings) => api.put<Record<string, never>>('/api/admin/settings', payload),

  listConversions: (page = 1, pageSize = 100) =>
    api.get<Paginated<AdminConversion>>('/api/admin/conversions', { params: { page, pageSize } }),
  subscriptionLink: (id: string) =>
    api.get<SubscriptionLink>(`/api/admin/conversions/${id}/subscription-link`),
  rotateToken: (id: string, tokenDays?: number | null) =>
    api.post<SubscriptionLink & { tokenExpiresAt: string | null }>(
      `/api/admin/conversions/${id}/rotate-token`,
      { tokenDays },
    ),
  removeConversion: (id: string) => api.delete<Record<string, never>>(`/api/admin/conversions/${id}`),
}
