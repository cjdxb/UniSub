<script setup lang="ts">
import { onMounted, reactive, ref, computed } from 'vue'
import Icon from '@/components/Icon.vue'
import Button from '@/components/ui/Button.vue'
import Field from '@/components/ui/Field.vue'
import TextInput from '@/components/ui/TextInput.vue'
import SelectInput from '@/components/ui/SelectInput.vue'
import Drawer from '@/components/ui/Drawer.vue'
import Modal from '@/components/ui/Modal.vue'
import ConfirmDialog from '@/components/ui/ConfirmDialog.vue'
import Badge from '@/components/ui/Badge.vue'
import StatusBadge from '@/components/ui/StatusBadge.vue'
import Banner from '@/components/ui/Banner.vue'
import EmptyState from '@/components/ui/EmptyState.vue'
import KV from '@/components/ui/KV.vue'
import { t, tf, errorText } from '@/i18n'
import { sourcesApi, ApiError, type SourceSubscription, type RefreshSourceResult } from '@/api'
import { toast } from '@/composables/toast'
import { formatDateTime } from '@/utils/format'

const items = ref<SourceSubscription[]>([])
const loading = ref(true)

const drawer = ref<{ mode: 'create' | 'edit'; item?: SourceSubscription } | null>(null)
const del = ref<SourceSubscription | null>(null)
const deleting = ref(false)

type RefreshState =
  | { state: 'loading'; item: SourceSubscription }
  | { state: 'ok'; item: SourceSubscription; result: RefreshSourceResult }
  | { state: 'error'; item: SourceSubscription; code: string }
const refresh = ref<RefreshState | null>(null)

function statusOf(s: SourceSubscription): string {
  if (s.lastErrorCode) return 'error'
  if (!s.lastFetchAt) return 'never'
  return 'ok'
}

async function load() {
  loading.value = true
  try {
    const data = await sourcesApi.list()
    items.value = data.items
  } catch (e) {
    toast(errorText(e instanceof ApiError ? e.code : undefined), 'error')
  } finally {
    loading.value = false
  }
}
onMounted(load)

async function refreshNow(item: SourceSubscription) {
  refresh.value = { state: 'loading', item }
  try {
    const result = await sourcesApi.refresh(item.id)
    refresh.value = { state: 'ok', item, result }
    await load()
  } catch (e) {
    refresh.value = { state: 'error', item, code: e instanceof ApiError ? e.code : 'FETCH_FAILED' }
  }
}

async function confirmDelete() {
  if (!del.value) return
  deleting.value = true
  try {
    await sourcesApi.remove(del.value.id)
    toast(t('已删除'))
    del.value = null
    await load()
  } catch (e) {
    toast(errorText(e instanceof ApiError ? e.code : undefined), 'error')
  } finally {
    deleting.value = false
  }
}

/* ---------- Drawer form ---------- */
const form = reactive({
  name: '',
  url: '',
  uaMode: 'none' as 'none' | 'custom',
  ua: '',
  nodeCacheTtlSeconds: 86400,
})
const formErr = reactive<{ name?: string; url?: string }>({})
const saving = ref(false)
const confirmClose = ref(false)

const dirty = computed(() => {
  const it = drawer.value?.item
  return (
    form.name !== (it?.name ?? '') ||
    !!form.url ||
    form.uaMode !== (it?.userAgent ? 'custom' : 'none') ||
    form.ua !== (it?.userAgent ?? '') ||
    form.nodeCacheTtlSeconds !== (it?.nodeCacheTtlSeconds ?? 86400)
  )
})

function openDrawer(mode: 'create' | 'edit', item?: SourceSubscription) {
  drawer.value = { mode, item }
  formErr.name = formErr.url = undefined
  form.name = item?.name ?? ''
  form.url = ''
  form.uaMode = item?.userAgent ? 'custom' : 'none'
  form.ua = item?.userAgent ?? ''
  form.nodeCacheTtlSeconds = item?.nodeCacheTtlSeconds ?? 86400
}

function tryClose() {
  if (dirty.value) confirmClose.value = true
  else drawer.value = null
}

async function save() {
  if (!drawer.value) return
  const mode = drawer.value.mode
  formErr.name = formErr.url = undefined
  if (!form.name.trim() || form.name.length > 64) formErr.name = t('订阅名为必填，1–64 字符')
  if (mode === 'create' && !/^https?:\/\/.+/.test(form.url.trim())) formErr.url = t('请输入合法的 http/https 订阅 URL')
  if (mode === 'edit' && form.url && !/^https?:\/\/.+/.test(form.url.trim())) formErr.url = t('URL 格式无效（仅支持 http/https）')
  if (formErr.name || formErr.url) return
  if (
    !Number.isInteger(form.nodeCacheTtlSeconds)
    || form.nodeCacheTtlSeconds < 600
    || form.nodeCacheTtlSeconds > 604800
  ) {
    toast(t('节点缓存时间必须是 600–604800 之间的整数秒。'), 'error')
    return
  }

  saving.value = true
  const payload = {
    name: form.name.trim(),
    ...(form.url.trim() ? { url: form.url.trim() } : {}),
    userAgent: form.uaMode === 'custom' ? form.ua.trim() : null,
    nodeCacheTtlSeconds: form.nodeCacheTtlSeconds,
  }
  try {
    if (mode === 'create') await sourcesApi.create(payload)
    else await sourcesApi.update(drawer.value.item!.id, payload)
    toast(t('保存成功'))
    drawer.value = null
    await load()
  } catch (e) {
    toast(errorText(e instanceof ApiError ? e.code : undefined), 'error')
  } finally {
    saving.value = false
  }
}
</script>

<template>
  <div class="page">
    <div class="page-head">
      <div class="ttl">
        <h1>{{ t('原始订阅') }}</h1>
        <div class="sub">{{ t('管理你保存的机场订阅，作为输出订阅的节点来源。') }}</div>
      </div>
      <div class="page-actions">
        <Button variant="primary" icon="plus" @click="openDrawer('create')">{{ t('新增订阅') }}</Button>
      </div>
    </div>

    <div v-if="loading" class="card card-pad muted">{{ t('加载中…') }}</div>

    <div v-else-if="items.length === 0" class="card">
      <EmptyState
        icon="inbox"
        :title="t('还没有原始订阅')"
        :desc="t('添加你的第一个机场订阅，UniSub 会从中提取节点信息用于合并转换。')"
      >
        <template #action>
          <Button variant="primary" icon="plus" @click="openDrawer('create')">{{ t('新增订阅') }}</Button>
        </template>
      </EmptyState>
    </div>

    <div v-else class="card" :style="{ overflow: 'hidden' }">
      <table class="tbl">
        <thead>
          <tr>
            <th>{{ t('订阅名') }}</th>
            <th>{{ t('URL 摘要') }}</th>
            <th>User Agent</th>
            <th>{{ t('最近拉取') }}</th>
            <th>{{ t('状态') }}</th>
            <th>{{ t('操作') }}</th>
          </tr>
        </thead>
        <tbody>
          <tr v-for="s in items" :key="s.id">
            <td>
              <div class="row gap-10">
                <div :style="{ width: '30px', height: '30px', borderRadius: '8px', background: 'var(--accent-soft)', color: 'var(--accent-text)', display: 'grid', placeItems: 'center', flex: 'none' }">
                  <Icon name="server" :style="{ width: '15px', height: '15px' }" />
                </div>
                <span :style="{ fontWeight: 560 }">{{ s.name }}</span>
              </div>
            </td>
            <td class="mono muted" :style="{ fontSize: '12.5px' }">{{ s.urlDisplay }}</td>
            <td>
              <span v-if="s.userAgent" class="mono" :style="{ fontSize: '12px', color: 'var(--text-secondary)' }">
                {{ s.userAgent.length > 16 ? s.userAgent.slice(0, 16) + '…' : s.userAgent }}
              </span>
              <Badge v-else tone="neutral">None</Badge>
            </td>
            <td class="muted" :style="{ fontSize: '12.5px' }">
              <span v-if="s.lastFetchAt">{{ formatDateTime(s.lastFetchAt) }}</span>
              <span v-else class="faint">{{ t('从未拉取') }}</span>
            </td>
            <td>
              <Badge v-if="statusOf(s) === 'error'" tone="danger" dot>{{ s.lastErrorCode || t('错误') }}</Badge>
              <StatusBadge v-else :status="statusOf(s)" />
            </td>
            <td class="actions">
              <div class="row-actions">
                <button class="icon-action" :title="t('强制刷新节点')" @click="refreshNow(s)"><Icon name="refresh" /></button>
                <button class="icon-action" :title="t('编辑')" @click="openDrawer('edit', s)"><Icon name="pencil" /></button>
                <button class="icon-action danger" :title="t('删除')" @click="del = s"><Icon name="trash" /></button>
              </div>
            </td>
          </tr>
        </tbody>
      </table>
    </div>

    <!-- Create / edit drawer -->
    <Drawer
      v-if="drawer"
      :title="drawer.mode === 'create' ? t('新增原始订阅') : t('编辑原始订阅')"
      :subtitle="drawer.mode === 'create' ? t('保存后可在创建输出订阅时选择合并。') : t('修改订阅信息。URL 出于安全不回显，需重新填写才会更新。')"
      @close="tryClose"
    >
      <Field
        :label="t('订阅名')"
        required
        :error="formErr.name"
        :hint="!formErr.name ? t('用于页面展示、合并选择和「订阅名-节点名称」自动重命名。') : undefined"
      >
        <TextInput :placeholder="t('例如：飞鸟机场')" v-model="form.name" :invalid="!!formErr.name" />
      </Field>

      <Field
        :label="t('订阅 URL')"
        :required="drawer.mode === 'create'"
        :error="formErr.url"
        :hint="!formErr.url ? (drawer.mode === 'edit' ? t('当前已脱敏保存，留空则保持不变。') : t('仅支持 http / https 协议。')) : undefined"
      >
        <div v-if="drawer.mode === 'edit'" :style="{ marginBottom: '8px' }">
          <span class="mono" :style="{ fontSize: '12px', color: 'var(--text-tertiary)' }">{{ t('当前：') + (drawer.item?.urlDisplay || '') }}</span>
        </div>
        <TextInput
          icon="link"
          placeholder="https://example.com/api/v1/client/subscribe?token=…"
          v-model="form.url"
          :invalid="!!formErr.url"
        />
      </Field>

      <Field label="User Agent" :hint="t('默认 None：拉取时不设置自定义 UA。')">
        <SelectInput v-model="form.uaMode">
          <option value="none">{{ t('不设置（None）') }}</option>
          <option value="custom">{{ t('自定义') }}</option>
        </SelectInput>
      </Field>
      <TextInput v-if="form.uaMode === 'custom'" mono placeholder="clash-verge/1.6.0" v-model="form.ua" />

      <Field
        :label="t('节点缓存时间')"
        :hint="t('每个原始订阅独立设置，范围 600–604800 秒，默认 86400 秒。')"
      >
        <input
          v-model.number="form.nodeCacheTtlSeconds"
          class="input"
          type="number"
          min="600"
          max="604800"
          step="1"
        />
      </Field>

      <div v-if="drawer.mode === 'edit'" :style="{ marginTop: '4px' }">
        <Banner tone="info">{{ t('保存后可在列表点击刷新按钮，强制重新拉取并更新节点缓存。') }}</Banner>
      </div>

      <template #footer>
        <Button variant="ghost" @click="tryClose">{{ t('取消') }}</Button>
        <Button variant="primary" :loading="saving" @click="save">{{ t('保存') }}</Button>
      </template>
    </Drawer>

    <ConfirmDialog
      v-if="confirmClose"
      :title="t('放弃更改？')"
      :confirmText="t('放弃')"
      danger
      :message="t('当前表单有未保存的修改，确定要放弃吗？')"
      @close="confirmClose = false"
      @confirm="((confirmClose = false), (drawer = null))"
    />

    <ConfirmDialog
      v-if="del"
      :title="t('删除原始订阅')"
      danger
      :confirmText="t('确认删除')"
      :message="tf('删除「{name}」后无法恢复，且已使用该订阅的输出订阅将无法自动刷新。确认删除吗？', { name: del.name })"
      @close="del = null"
      @confirm="confirmDelete"
    />

    <!-- Source refresh result -->
    <Modal v-if="refresh" :title="t('刷新原始订阅')" :subtitle="refresh.item.name" @close="refresh = null">
      <div v-if="refresh.state === 'loading'" class="row gap-12" :style="{ padding: '20px 4px' }">
        <span class="spinner" /><span class="muted">{{ t('正在拉取并解析订阅内容…') }}</span>
      </div>
      <div v-else-if="refresh.state === 'ok'" class="stack gap-16">
        <Banner tone="accent" icon="checkCircle">{{ t('拉取成功') }}</Banner>
        <div class="row gap-20" :style="{ padding: '4px 2px' }">
          <KV :k="t('节点类型')">{{ refresh.result.types.join('、') }}</KV>
          <KV :k="t('解析节点数')"><span :style="{ color: 'var(--accent-text)', fontWeight: 640 }">{{ refresh.result.nodeCount }}</span></KV>
        </div>
      </div>
      <div v-else class="stack gap-12">
        <Banner tone="danger">{{ errorText(refresh.code) }}</Banner>
        <div class="mono faint" :style="{ fontSize: '12px' }">{{ t('错误代码：') + refresh.code }}</div>
      </div>
      <template #footer>
        <Button variant="secondary" @click="refresh = null">{{ t('关闭') }}</Button>
      </template>
    </Modal>
  </div>
</template>
