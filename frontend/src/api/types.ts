// Shared API DTO types, aligned with the Flask backend serializers.

export type Role = 'admin' | 'user'

export interface User {
  id: string
  username: string
  role: Role
  locale?: string
}

export interface LocaleOption {
  code: string
  nameKey: string
}

export interface I18nConfig {
  siteName: string
  siteSubtitle: string
  defaultLocale: string
  supportedLocales: LocaleOption[]
}

export interface SourceSubscription {
  id: string
  name: string
  urlDisplay: string | null
  userAgent: string | null
  enabled: boolean
  nodeCacheTtlSeconds: number
  lastFetchAt: string | null
  lastErrorCode: string | null
  lastErrorKey: string | null
  lastErrorParams: Record<string, unknown> | null
  createdAt?: string
  updatedAt?: string
}

export interface RefreshSourceResult {
  types: string[]
  nodeCount: number
  sampleNodeNames: string[]
}

export interface ConversionSourceRef {
  id: string
  name: string | null
  lastErrorCode?: string | null
  lastErrorKey?: string | null
}

export type TokenStatus = 'active' | 'expired' | 'soon'
export type OutputFormat = 'clash' | 'clash_meta' | 'sing_box'

export interface Conversion {
  id: string
  name: string
  sourceIds?: string[]
  sourceSubscriptions?: ConversionSourceRef[]
  ruleId: string | null
  ruleName: string | null
  autoRenameNodes: boolean
  outputFormat: OutputFormat
  nodeCount: number | null
  tokenStatus?: TokenStatus
  tokenDisplay: string
  subscriptionUrlMasked?: string
  tokenExpiresAt: string | null
  tokenRotatedAt?: string | null
  lastSuccessAt: string | null
  lastRefreshAt: string | null
  lastErrorCode: string | null
  lastErrorKey: string | null
  lastErrorParams?: Record<string, unknown> | null
  sampleNodeNames?: string[]
  status: string
  createdAt?: string
}

export interface CreateConversionResult {
  conversionId: string
  subscriptionUrl: string
  subscriptionUrlMasked: string
  nodeCount: number
  sampleNodeNames: string[]
  tokenExpiresAt: string | null
  outputFormat: OutputFormat
}

export interface SubscriptionLink {
  subscriptionUrl: string
  subscriptionUrlMasked: string
}

export interface ConversionLog {
  id: string
  action: string
  success: boolean
  errorCode: string | null
  errorKey: string | null
  errorParams: Record<string, unknown> | null
  nodeCount: number | null
  createdAt: string | null
}

export interface Rule {
  id: string
  name: string
  isSystem: boolean
  isDefault: boolean
  enabled: boolean
  content?: string
  createdAt?: string
  updatedAt?: string
}

export interface RuleValidationError {
  line?: number
  column?: number
  messageKey: string
  messageParams?: Record<string, unknown>
}

export interface RuleValidationResult {
  valid: boolean
  errors: RuleValidationError[]
}

export interface RenameRule {
  pattern: string
  replacement: string
  type?: string
}

export interface UserSettings {
  locale: string
  defaultRuleId: string | null
  defaultAutoRenameNodes: boolean
  filterKeywords: string[]
  keepKeywords: string[]
  renameRules: RenameRule[]
  removeEmoji: boolean
  removeMultiplier: boolean
  removeInfoNodes: boolean
}

export interface SystemSettings {
  siteName: string
  siteSubtitle: string
  siteUrl: string
  outputCacheTtlSeconds: number
  requestTimeoutSeconds: number
  maxSubscriptionSizeMb: number
  maxNodeCount: number
  fallbackToLastSuccess: boolean
  allowYamlPreview: boolean
  allowYamlDownload: boolean
  defaultTokenDays: number
  maxTokenDays: number
  defaultLocale: string
  supportedLocales: string[]
}

export interface AdminConversion extends Conversion {
  user?: { id: string; username: string }
}

export interface ContentWithMeta {
  content: string
  updatedAt?: string
  outputFormat?: OutputFormat
}
