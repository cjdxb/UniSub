<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import Icon from '@/components/Icon.vue'
import Button from '@/components/ui/Button.vue'
import Tabs from '@/components/ui/Tabs.vue'
import Badge from '@/components/ui/Badge.vue'
import Banner from '@/components/ui/Banner.vue'
import Modal from '@/components/ui/Modal.vue'
import ConfirmDialog from '@/components/ui/ConfirmDialog.vue'
import CopyButton from '@/components/ui/CopyButton.vue'
import YamlView from '@/components/ui/YamlView.vue'
import KV from '@/components/ui/KV.vue'
import TokenBadge from '@/components/TokenBadge.vue'
import { t, tf, errorText } from '@/i18n'
import {
  conversionsApi,
  ApiError,
  type Conversion,
  type ConversionLog,
} from '@/api'
import { toast } from '@/composables/toast'
import { formatDate, formatDateTime, tokenStatusOf } from '@/utils/format'

const route = useRoute()
const router = useRouter()
const id = route.params.id as string

const conv = ref<Conversion | null>(null)
const loading = ref(true)
const banner = ref(route.query.created === '1')

const tab = ref<'link' | 'nodes' | 'yaml' | 'errors'>('link')
const tabs = computed(() => [
  { id: 'link', label: t('订阅链接'), icon: 'link' },
  { id: 'nodes', label: t('节点信息'), icon: 'server' },
  { id: 'yaml', label: t('预览 / 下载'), icon: 'fileCode' },
  { id: 'errors', label: t('错误记录'), icon: 'alert' },
])

const refreshing = ref(false)
const showAllNodes = ref(false)
const previewOpen = ref(false)
const previewContent = ref('')
const reset = ref(false)
const resetDoneUrl = ref<string | null>(null)
const expModal = ref(false)
const del = ref(false)
const logs = ref<ConversionLog[]>([])
const fullLink = ref<string | null>(null)

const tokenStatus = computed(() => (conv.value ? tokenStatusOf(conv.value.tokenExpiresAt, conv.value.tokenStatus) : 'active'))
const sourceNames = computed(() => (conv.value?.sourceSubscriptions || []).map((s) => s.name || t('已删除')))
const nodeNames = computed(() => conv.value?.sampleNodeNames || [])
const outputFormatName = computed(() => {
  const format = conv.value?.outputFormat
  if (format === 'clash') return 'Clash'
  if (format === 'sing_box') return 'Sing-Box'
  return 'Clash Meta / Mihomo / OpenClash'
})
const outputFileType = computed(() => conv.value?.outputFormat === 'sing_box' ? 'JSON' : 'YAML')

async function load() {
  loading.value = true
  try {
    conv.value = await conversionsApi.get(id)
  } catch (e) {
    toast(errorText(e instanceof ApiError ? e.code : undefined), 'error')
    router.replace({ name: 'conversions' })
  } finally {
    loading.value = false
  }
}
onMounted(async () => {
  await load()
  try {
    const data = await conversionsApi.logs(id)
    logs.value = data.items
  } catch {
    /* logs are best-effort */
  }
})

async function refreshNow() {
  refreshing.value = true
  try {
    await conversionsApi.refresh(id)
    toast(t('刷新成功'))
    await load()
  } catch (e) {
    toast(errorText(e instanceof ApiError ? e.code : undefined), 'error')
  } finally {
    refreshing.value = false
  }
}

async function openPreview() {
  if (previewOpen.value) {
    previewOpen.value = false
    return
  }
  try {
    const data = await conversionsApi.preview(id)
    previewContent.value = data.content
    previewOpen.value = true
  } catch (e) {
    toast(errorText(e instanceof ApiError ? e.code : undefined), 'error')
  }
}

function download() {
  window.open(conversionsApi.downloadUrl(id), '_blank')
}

/** Fetch the full subscription link (with token) on demand and copy it. */
async function copyLink() {
  try {
    const data = await conversionsApi.subscriptionLink(id)
    fullLink.value = data.subscriptionUrl
    if (navigator.clipboard) await navigator.clipboard.writeText(data.subscriptionUrl)
    toast(t('已复制到剪贴板'))
  } catch (e) {
    toast(errorText(e instanceof ApiError ? e.code : undefined), 'error')
  }
}

/* token presets → days (null = never) */
const presets: [string, number | null][] = [
  [t('30 天'), 30],
  [t('90 天'), 90],
  [t('180 天'), 180],
  [t('1 年'), 365],
  [t('永不过期'), null],
]
const selDays = ref<number | null>(90)

async function saveExpiry() {
  try {
    await conversionsApi.setTokenExpiration(id, selDays.value)
    toast(t('过期时间已更新'))
    expModal.value = false
    await load()
  } catch (e) {
    toast(errorText(e instanceof ApiError ? e.code : undefined), 'error')
  }
}

async function confirmReset() {
  try {
    const data = await conversionsApi.rotateToken(id)
    reset.value = false
    resetDoneUrl.value = data.subscriptionUrl
    await load()
  } catch (e) {
    toast(errorText(e instanceof ApiError ? e.code : undefined), 'error')
  }
}

async function confirmDelete() {
  try {
    await conversionsApi.remove(id)
    toast(t('已删除'))
    router.replace({ name: 'conversions' })
  } catch (e) {
    toast(errorText(e instanceof ApiError ? e.code : undefined), 'error')
  }
}
</script>

<template>
  <div class="page" :style="{ maxWidth: '880px' }">
    <div v-if="refreshing" class="fullload">
      <span class="spinner lg" /><div class="txt">{{ t('正在重新拉取并转换…') }}</div>
    </div>

    <div class="row gap-8" :style="{ marginBottom: '18px' }">
      <button class="btn btn-ghost btn-sm" @click="router.push({ name: 'conversions' })">
        <Icon name="arrowLeft" /><span>{{ t('返回列表') }}</span>
      </button>
    </div>

    <div v-if="loading" class="card card-pad muted">{{ t('加载中…') }}</div>

    <template v-else-if="conv">
      <div v-if="banner" :style="{ marginBottom: '20px' }">
        <Banner tone="accent" icon="checkCircle">
          <strong>{{ t('转换成功！') }}</strong>{{ t(' 订阅已生成，可在「订阅链接」中复制到客户端。') }}
        </Banner>
      </div>

      <div class="page-head">
        <div class="ttl">
          <div class="row gap-10">
            <h1>{{ conv.name }}</h1>
            <Badge tone="info">{{ outputFormatName }}</Badge>
            <Badge v-if="conv.lastErrorCode" tone="danger" dot>{{ t('错误') }}</Badge>
            <Badge v-else tone="success" dot>{{ t('正常') }}</Badge>
          </div>
          <div class="sub">
            {{ t('合并 ') + sourceNames.length + t(' 个原始订阅 · 规则：') + (conv.ruleName || '—') + (conv.autoRenameNodes ? t(' · 自动重命名') : '') }}
          </div>
        </div>
        <div class="page-actions">
          <Button variant="secondary" icon="refresh" @click="refreshNow">{{ t('立即刷新') }}</Button>
          <Button variant="danger-soft" icon="trash" @click="del = true">{{ t('删除') }}</Button>
        </div>
      </div>

      <!-- stat strip -->
      <div class="card card-pad" :style="{ marginBottom: '18px', display: 'grid', gridTemplateColumns: 'repeat(4,1fr)', gap: '8px' }">
        <KV :k="t('节点数量')"><span :style="{ color: 'var(--accent-text)', fontWeight: 680, fontSize: '20px' }">{{ conv.nodeCount || 0 }}</span></KV>
        <KV :k="t('Token 状态')"><TokenBadge :expires-at="conv.tokenExpiresAt" :status="conv.tokenStatus" /></KV>
        <KV :k="t('过期时间')">{{ conv.tokenExpiresAt ? formatDate(conv.tokenExpiresAt) : t('永不过期') }}</KV>
        <KV :k="t('最近成功刷新')">{{ formatDateTime(conv.lastSuccessAt) || '—' }}</KV>
      </div>

      <div class="card" :style="{ overflow: 'hidden' }">
        <div :style="{ padding: '0 8px' }"><Tabs :tabs="tabs" v-model="tab" /></div>
        <div class="card-pad">
          <!-- link tab -->
          <div v-if="tab === 'link'" class="stack gap-20">
            <Banner v-if="tokenStatus === 'expired'" tone="danger">
              {{ t('Token 已过期，客户端无法继续拉取。请重置 Token 或延长有效期。') }}
            </Banner>
            <div class="field">
              <label class="label">{{ t('订阅链接') }}</label>
              <div class="row gap-10">
                <div class="input mono" :style="{ display: 'flex', alignItems: 'center', color: 'var(--text-secondary)', userSelect: 'none' }">
                  {{ conv.subscriptionUrlMasked }}
                </div>
                <Button variant="secondary" icon="copy" @click="copyLink">{{ t('复制链接') }}</Button>
              </div>
              <div class="hint" :style="{ marginTop: '7px' }">
                {{ t('出于安全，页面仅展示脱敏链接；点击「复制链接」会复制包含完整 token 的真实链接。') }}
              </div>
            </div>
            <div class="divider" />
            <div class="row between wrap gap-12">
              <div class="stack gap-4">
                <span class="label">{{ t('Token 管理') }}</span>
                <span class="faint" :style="{ fontSize: '12.5px' }">
                  {{ t('当前状态 ') }}
                  <TokenBadge :expires-at="conv.tokenExpiresAt" :status="conv.tokenStatus" />
                  {{ tf('，{date} 过期', { date: conv.tokenExpiresAt ? formatDate(conv.tokenExpiresAt) : t('永不过期') }) }}
                </span>
              </div>
              <div class="row gap-10">
                <Button variant="secondary" icon="calendar" @click="expModal = true">{{ t('修改过期时间') }}</Button>
                <Button variant="secondary" icon="rotate" @click="reset = true">{{ t('重置 Token') }}</Button>
              </div>
            </div>
          </div>

          <!-- nodes tab -->
          <div v-else-if="tab === 'nodes'" class="stack gap-16">
            <div class="row gap-20">
              <KV :k="t('节点总数')"><span :style="{ fontWeight: 640 }">{{ conv.nodeCount || 0 }}</span></KV>
              <KV :k="t('最近成功刷新')">{{ formatDateTime(conv.lastSuccessAt) || '—' }}</KV>
            </div>
            <div v-if="(conv.nodeCount || 0) > 0 && nodeNames.length" class="stack gap-8">
              <div class="section-title">{{ t('节点名称') }}</div>
              <div class="row wrap gap-6">
                <span
                  v-for="(n, i) in (showAllNodes ? nodeNames : nodeNames.slice(0, 12))"
                  :key="i"
                  class="tagchip"
                  :style="{ paddingRight: '10px' }"
                >
                  <Icon name="dot" :style="{ width: '10px', height: '10px', color: 'var(--accent)' }" /><span>{{ n }}</span>
                </span>
              </div>
              <button
                v-if="nodeNames.length > 12"
                class="btn btn-ghost btn-sm"
                :style="{ alignSelf: 'flex-start' }"
                @click="showAllNodes = !showAllNodes"
              >
                {{ showAllNodes ? t('收起') : tf('展开剩余 {n} 个', { n: nodeNames.length - 12 }) }}
              </button>
            </div>
            <Banner v-else tone="warning">{{ t('当前没有可用节点，请检查原始订阅拉取状态。') }}</Banner>
          </div>

          <!-- yaml tab -->
          <div v-else-if="tab === 'yaml'" class="stack gap-14">
            <div class="row between">
              <div class="section-title">{{ tf('生成的 {type} 配置', { type: outputFileType }) }}</div>
              <div class="row gap-8">
                <Button size="sm" variant="secondary" :icon="previewOpen ? 'chevDown' : 'eye'" @click="openPreview">
                  {{ previewOpen ? t('收起预览') : tf('预览 {type}', { type: outputFileType }) }}
                </Button>
                <Button size="sm" variant="secondary" icon="download" @click="download">{{ tf('下载 {type}', { type: outputFileType }) }}</Button>
              </div>
            </div>
            <YamlView v-if="previewOpen" :code="previewContent" :style="{ maxHeight: '420px' }" />
            <div v-else class="code" :style="{ padding: '28px', textAlign: 'center', color: 'var(--text-tertiary)', fontSize: '13px' }">
              {{ tf('点击「预览 {type}」查看生成的配置内容', { type: outputFileType }) }}
            </div>
          </div>

          <!-- errors tab -->
          <div v-else class="stack gap-10">
            <template v-if="logs.filter((l) => !l.success).length">
              <div
                v-for="l in logs.filter((x) => !x.success)"
                :key="l.id"
                class="row gap-12"
                :style="{ padding: '12px 14px', border: '1px solid var(--border)', borderRadius: 'var(--r-md)', alignItems: 'flex-start' }"
              >
                <Icon name="alertCircle" :style="{ width: '17px', height: '17px', color: 'var(--danger)', flex: 'none', marginTop: '1px' }" />
                <div class="stack grow gap-3">
                  <div class="row gap-8" :style="{ alignItems: 'center' }">
                    <span class="mono" :style="{ fontSize: '12px', fontWeight: 600, color: 'var(--danger-text)' }">{{ l.errorCode }}</span>
                    <span class="faint" :style="{ fontSize: '11.5px' }">{{ formatDateTime(l.createdAt) }}</span>
                  </div>
                  <span :style="{ fontSize: '13px' }">{{ errorText(l.errorCode) }}</span>
                </div>
              </div>
            </template>
            <div v-else class="empty" :style="{ padding: '40px 8px' }">
              <div class="ico"><Icon name="checkCircle" /></div>
              <h3>{{ t('没有错误记录') }}</h3>
              <p>{{ t('最近的转换都已成功完成。') }}</p>
            </div>
          </div>
        </div>
      </div>
    </template>

    <!-- Reset token confirm -->
    <ConfirmDialog
      v-if="reset"
      :title="t('重置 Token')"
      danger
      :confirmText="t('确认重置')"
      :message="t('重置后旧 Token 立即失效，已分发的订阅链接将无法使用，需要重新分发新链接。确认重置吗？')"
      @close="reset = false"
      @confirm="confirmReset"
    />

    <!-- New token one-time display -->
    <Modal v-if="resetDoneUrl" :title="t('新 Token 已生成')" @close="resetDoneUrl = null">
      <div class="stack gap-14">
        <Banner tone="warning"><strong>{{ t('此链接不会再次展示，请立即复制。') }}</strong></Banner>
        <div class="code mono" :style="{ padding: '12px 14px', wordBreak: 'break-all', fontSize: '12.5px' }">{{ resetDoneUrl }}</div>
        <CopyButton :text="resetDoneUrl" :label="t('复制新链接')" block variant="secondary" />
      </div>
      <template #footer>
        <Button variant="primary" @click="resetDoneUrl = null">{{ t('我已复制，关闭') }}</Button>
      </template>
    </Modal>

    <!-- Change expiry -->
    <Modal v-if="expModal" :title="t('修改 Token 过期时间')" :subtitle="t('不可超过系统设定的最大有效期。')" @close="expModal = false">
      <div class="stack gap-8">
        <div
          v-for="[label, days] in presets"
          :key="label"
          class="checkitem"
          :class="{ sel: selDays === days }"
          @click="selDays = days"
        >
          <div class="radiodot" />
          <span class="grow" :style="{ fontWeight: 540 }">{{ label }}</span>
        </div>
      </div>
      <template #footer>
        <Button variant="ghost" @click="expModal = false">{{ t('取消') }}</Button>
        <Button variant="primary" @click="saveExpiry">{{ t('确认') }}</Button>
      </template>
    </Modal>

    <!-- Delete -->
    <ConfirmDialog
      v-if="del"
      :title="t('删除输出订阅')"
      danger
      :confirmText="t('确认删除')"
      :message="tf('删除「{name}」后该订阅链接将立即失效，客户端无法继续自动更新。确认删除吗？', { name: conv?.name || '' })"
      @close="del = false"
      @confirm="confirmDelete"
    />
  </div>
</template>
