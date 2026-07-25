<script setup lang="ts">
import { onMounted, ref } from 'vue'
import { useRouter } from 'vue-router'
import Icon from '@/components/Icon.vue'
import Button from '@/components/ui/Button.vue'
import Badge from '@/components/ui/Badge.vue'
import StatusBadge from '@/components/ui/StatusBadge.vue'
import EmptyState from '@/components/ui/EmptyState.vue'
import ConfirmDialog from '@/components/ui/ConfirmDialog.vue'
import TokenBadge from '@/components/TokenBadge.vue'
import { t, tf, errorText } from '@/i18n'
import { conversionsApi, ApiError, type Conversion } from '@/api'
import { toast } from '@/composables/toast'
import { formatDateTime } from '@/utils/format'

const router = useRouter()
const items = ref<Conversion[]>([])
const loading = ref(true)
const del = ref<Conversion | null>(null)
const copyingId = ref<string | null>(null)
const copiedId = ref<string | null>(null)
let copiedTimer: ReturnType<typeof setTimeout> | undefined

async function load() {
  loading.value = true
  try {
    const data = await conversionsApi.list()
    items.value = data.items
  } catch (e) {
    toast(errorText(e instanceof ApiError ? e.code : undefined), 'error')
  } finally {
    loading.value = false
  }
}
onMounted(load)

function sourceNames(c: Conversion): string[] {
  return (c.sourceSubscriptions || []).map((s) => s.name || t('已删除'))
}
function outputFormatName(c: Conversion): string {
  if (c.outputFormat === 'clash') return 'Clash'
  if (c.outputFormat === 'sing_box') return 'Sing-Box'
  return 'Clash Meta / Mihomo'
}

function openDetail(c: Conversion) {
  router.push({ name: 'conversion-detail', params: { id: c.id } })
}

async function copyLink(c: Conversion) {
  if (copyingId.value) return
  copyingId.value = c.id
  try {
    const data = await conversionsApi.subscriptionLink(c.id)
    if (!navigator.clipboard) throw new Error('Clipboard API unavailable')
    await navigator.clipboard.writeText(data.subscriptionUrl)
    copiedId.value = c.id
    toast(t('已复制到剪贴板'))
    clearTimeout(copiedTimer)
    copiedTimer = setTimeout(() => {
      if (copiedId.value === c.id) copiedId.value = null
    }, 1600)
  } catch (e) {
    toast(errorText(e instanceof ApiError ? e.code : undefined), 'error')
  } finally {
    copyingId.value = null
  }
}

async function confirmDelete() {
  if (!del.value) return
  try {
    await conversionsApi.remove(del.value.id)
    toast(t('已删除'))
    del.value = null
    await load()
  } catch (e) {
    toast(errorText(e instanceof ApiError ? e.code : undefined), 'error')
  }
}
</script>

<template>
  <div class="page">
    <div class="page-head">
      <div class="ttl">
        <h1>{{ t('输出订阅') }}</h1>
        <div class="sub">{{ t('合并多个原始订阅，生成适配常见客户端平台的订阅配置。') }}</div>
      </div>
      <div class="page-actions">
        <Button variant="primary" icon="plus" @click="router.push({ name: 'conversion-new' })">
          {{ t('新建输出订阅') }}
        </Button>
      </div>
    </div>

    <div v-if="loading" class="card card-pad muted">{{ t('加载中…') }}</div>

    <div v-else-if="items.length === 0" class="card">
      <EmptyState
        icon="share"
        :title="t('还没有输出订阅')"
        :desc="t('选择一个或多个原始订阅进行合并，生成带专属 token 的订阅链接。')"
      >
        <template #action>
          <Button variant="primary" icon="plus" @click="router.push({ name: 'conversion-new' })">
            {{ t('新建输出订阅') }}
          </Button>
        </template>
      </EmptyState>
    </div>

    <div v-else class="card" :style="{ overflow: 'hidden' }">
      <table class="tbl">
        <thead>
          <tr>
            <th>{{ t('订阅名') }}</th>
            <th>{{ t('已选原始订阅') }}</th>
            <th>{{ t('节点数') }}</th>
            <th>{{ t('最近刷新') }}</th>
            <th>Token</th>
            <th>{{ t('状态') }}</th>
            <th>{{ t('操作') }}</th>
          </tr>
        </thead>
        <tbody>
          <tr v-for="c in items" :key="c.id" :style="{ cursor: 'pointer' }" @click="openDetail(c)">
            <td>
              <div class="row gap-10">
                <div :style="{ width: '30px', height: '30px', borderRadius: '8px', background: 'var(--accent-soft)', color: 'var(--accent-text)', display: 'grid', placeItems: 'center', flex: 'none' }">
                  <Icon name="share" :style="{ width: '15px', height: '15px' }" />
                </div>
                <div class="stack">
                  <span :style="{ fontWeight: 560 }">{{ c.name }}</span>
                  <span class="faint" :style="{ fontSize: '11px' }">
                    {{ outputFormatName(c) + (c.autoRenameNodes ? (' · ' + t('自动重命名')) : '') }}
                  </span>
                </div>
              </div>
            </td>
            <td :style="{ maxWidth: '220px' }">
              <div class="row gap-6 wrap">
                <Badge v-for="(n, i) in sourceNames(c).slice(0, 2)" :key="i" tone="neutral">{{ n }}</Badge>
                <Badge v-if="sourceNames(c).length > 2" tone="neutral">+{{ sourceNames(c).length - 2 }}</Badge>
              </div>
            </td>
            <td>
              <span v-if="(c.nodeCount || 0) > 0" :style="{ fontWeight: 600 }">{{ c.nodeCount }}</span>
              <span v-else class="faint">—</span>
            </td>
            <td class="muted" :style="{ fontSize: '12.5px' }">{{ formatDateTime(c.lastRefreshAt) }}</td>
            <td><TokenBadge :expires-at="c.tokenExpiresAt" :status="c.tokenStatus" /></td>
            <td>
              <Badge v-if="c.lastErrorCode" tone="danger" dot>{{ t('错误') }}</Badge>
              <StatusBadge v-else status="ok" />
            </td>
            <td class="actions" @click.stop>
              <div class="row-actions">
                <Button
                  variant="ghost"
                  size="sm"
                  :icon="copiedId === c.id ? 'check' : 'copy'"
                  :loading="copyingId === c.id"
                  :disabled="copyingId !== null && copyingId !== c.id"
                  :title="copiedId === c.id ? t('已复制') : t('复制链接')"
                  :aria-label="copiedId === c.id ? t('已复制') : t('复制链接')"
                  @click="copyLink(c)"
                />
                <button class="icon-action" :title="t('查看详情')" @click="openDetail(c)"><Icon name="eye" /></button>
                <button class="icon-action danger" :title="t('删除')" @click="del = c"><Icon name="trash" /></button>
              </div>
            </td>
          </tr>
        </tbody>
      </table>
    </div>

    <ConfirmDialog
      v-if="del"
      :title="t('删除输出订阅')"
      danger
      :confirmText="t('确认删除')"
      :message="tf('删除「{name}」后该订阅链接将立即失效，已使用该链接的客户端无法继续自动更新。确认删除吗？', { name: del.name })"
      @close="del = null"
      @confirm="confirmDelete"
    />
  </div>
</template>
