<script setup lang="ts">
import { onMounted, reactive, ref, watch } from 'vue'
import Icon from '@/components/Icon.vue'
import Button from '@/components/ui/Button.vue'
import Badge from '@/components/ui/Badge.vue'
import StatusBadge from '@/components/ui/StatusBadge.vue'
import Banner from '@/components/ui/Banner.vue'
import Modal from '@/components/ui/Modal.vue'
import ConfirmDialog from '@/components/ui/ConfirmDialog.vue'
import CodeEditor from '@/components/ui/CodeEditor.vue'
import YamlView from '@/components/ui/YamlView.vue'
import Switch from '@/components/ui/Switch.vue'
import SelectInput from '@/components/ui/SelectInput.vue'
import KV from '@/components/ui/KV.vue'
import TokenBadge from '@/components/TokenBadge.vue'
import { t, tf, errorText } from '@/i18n'
import {
  adminApi,
  ApiError,
  type AdminConversion,
  type OutputFormat,
  type SystemSettings,
} from '@/api'
import { toast } from '@/composables/toast'
import { formatDateTime } from '@/utils/format'
import { useAppStore } from '@/stores/app'

const SUB = [
  { id: 'template', label: '系统输出模板', icon: 'box' },
  { id: 'rules', label: '系统默认规则', icon: 'rules' },
  { id: 'conversions', label: '系统转换记录', icon: 'history' },
  { id: 'settings', label: '系统设置', icon: 'cog' },
]
const sub = ref<'template' | 'rules' | 'conversions' | 'settings'>('template')

/* ---------- template ---------- */
const tplContent = ref('')
const tplValidation = ref<boolean | null>(null)
const tplBusy = ref(false)
const tplPreview = ref(false)
const tplPreviewYaml = ref('')
const tplFormat = ref<OutputFormat>('clash_meta')
const tplFileType = () => tplFormat.value === 'sing_box' ? 'JSON' : 'YAML'

async function loadTemplate() {
  try {
    const data = await adminApi.getTemplate(tplFormat.value)
    tplContent.value = data.content
    tplValidation.value = null
  } catch (e) {
    toast(errorText(e instanceof ApiError ? e.code : undefined), 'error')
  }
}
async function validateTemplate() {
  tplBusy.value = true
  try {
    const res = await adminApi.validateTemplate(tplContent.value, tplFormat.value)
    tplValidation.value = res.valid
    if (!res.valid) toast(t('校验未通过，请修正后再保存'), 'error')
  } catch (e) {
    toast(errorText(e instanceof ApiError ? e.code : undefined), 'error')
  } finally {
    tplBusy.value = false
  }
}
async function openTplPreview() {
  try {
    const data = await adminApi.previewTemplate(tplContent.value, tplFormat.value)
    tplPreviewYaml.value = data.content
    tplPreview.value = true
  } catch (e) {
    toast(errorText(e instanceof ApiError ? e.code : undefined), 'error')
  }
}
async function saveTemplate() {
  try {
    await adminApi.updateTemplate(tplContent.value, tplFormat.value)
    toast(t('模板已保存'))
  } catch (e) {
    toast(errorText(e instanceof ApiError ? e.code : undefined), 'error')
  }
}

/* ---------- system rules ---------- */
const sysContent = ref('')
async function loadSysRules() {
  try {
    const data = await adminApi.getSystemRules()
    sysContent.value = data.content
  } catch (e) {
    toast(errorText(e instanceof ApiError ? e.code : undefined), 'error')
  }
}
async function validateSysRules() {
  try {
    const res = await adminApi.validateSystemRules(sysContent.value)
    toast(res.valid ? t('校验通过') : t('校验未通过，请修正后再保存'), res.valid ? 'success' : 'error')
  } catch (e) {
    toast(errorText(e instanceof ApiError ? e.code : undefined), 'error')
  }
}
async function saveSysRules() {
  try {
    await adminApi.updateSystemRules(sysContent.value)
    toast(t('系统默认规则已保存'))
  } catch (e) {
    toast(errorText(e instanceof ApiError ? e.code : undefined), 'error')
  }
}

/* ---------- system conversions ---------- */
const convItems = ref<AdminConversion[]>([])
const convLoading = ref(false)
const viewConv = ref<AdminConversion | null>(null)
const resetConv = ref<AdminConversion | null>(null)
const delConv = ref<AdminConversion | null>(null)

async function loadConversions() {
  convLoading.value = true
  try {
    const data = await adminApi.listConversions()
    convItems.value = data.items
  } catch (e) {
    toast(errorText(e instanceof ApiError ? e.code : undefined), 'error')
  } finally {
    convLoading.value = false
  }
}
async function confirmResetConv() {
  if (!resetConv.value) return
  try {
    await adminApi.rotateToken(resetConv.value.id)
    toast(t('Token 已重置，请通知用户更新链接'))
    resetConv.value = null
    await loadConversions()
  } catch (e) {
    toast(errorText(e instanceof ApiError ? e.code : undefined), 'error')
  }
}
async function confirmDelConv() {
  if (!delConv.value) return
  try {
    await adminApi.removeConversion(delConv.value.id)
    toast(t('已删除'))
    delConv.value = null
    await loadConversions()
  } catch (e) {
    toast(errorText(e instanceof ApiError ? e.code : undefined), 'error')
  }
}

/* ---------- system settings ---------- */
const settings = reactive<SystemSettings>({
  siteName: 'UniSub',
  siteSubtitle: '订阅转换工具',
  siteUrl: '',
  outputCacheTtlSeconds: 86400,
  requestTimeoutSeconds: 15,
  maxSubscriptionSizeMb: 5,
  maxNodeCount: 500,
  fallbackToLastSuccess: true,
  allowYamlPreview: true,
  allowYamlDownload: true,
  defaultTokenDays: 90,
  maxTokenDays: 365,
  defaultLocale: 'zh-CN',
  supportedLocales: ['zh-CN'],
})
const settingsSaving = ref(false)
const appStore = useAppStore()
const currentOrigin = window.location.origin
function setText(key: keyof SystemSettings, v: string) {
  ;(settings as Record<string, unknown>)[key] = v
}
function setNum(key: keyof SystemSettings, v: string) {
  ;(settings as Record<string, unknown>)[key] = Number(v)
}
function setBool(key: keyof SystemSettings, v: boolean) {
  ;(settings as Record<string, unknown>)[key] = v
}
const numRows: [keyof SystemSettings, string, string, string, number, number?][] = [
  ['outputCacheTtlSeconds', t('输出订阅缓存时间'), t('设为 0 时不缓存生成结果；最大 86400 秒。'), t('秒'), 0, 86400],
  ['requestTimeoutSeconds', t('请求超时时间'), t('拉取原始订阅的超时时间。'), t('秒'), 1],
  ['maxSubscriptionSizeMb', t('最大订阅大小'), t('拉取内容超出此大小将报错。'), 'MB', 1],
  ['maxNodeCount', t('单次最大节点数量'), t('合并后超出此数量将报错。'), '', 1],
  ['defaultTokenDays', t('默认 Token 有效期'), t('创建输出订阅时 Token 默认有效期。'), t('天'), 1],
  ['maxTokenDays', t('Token 最大有效期'), t('用户能设置的最大过期时间。'), t('天'), 1],
]
const toggleRows: [keyof SystemSettings, string, string][] = [
  ['fallbackToLastSuccess', t('刷新失败是否回退'), t('刷新失败时返回上一次成功生成的 YAML。')],
  ['allowYamlPreview', t('允许预览 YAML'), t('关闭后隐藏用户的预览入口。')],
  ['allowYamlDownload', t('允许下载 YAML'), t('关闭后隐藏用户的下载入口。')],
]
async function loadSettings() {
  try {
    const data = await adminApi.getSettings()
    Object.assign(settings, data)
  } catch (e) {
    toast(errorText(e instanceof ApiError ? e.code : undefined), 'error')
  }
}
async function saveSettings() {
  settingsSaving.value = true
  try {
    const siteUrl = settings.siteUrl.trim()
    if (siteUrl) {
      try {
        const parsed = new URL(siteUrl)
        if (
          !['http:', 'https:'].includes(parsed.protocol)
          || parsed.username
          || parsed.password
          || parsed.pathname !== '/'
          || parsed.search
          || parsed.hash
        ) throw new Error('invalid site URL')
      } catch {
        toast(t('网站地址格式无效，请输入仅包含协议、域名或 IP 及端口的完整地址。'), 'error')
        return
      }
    }
    const payload = {
      ...settings,
      siteName: settings.siteName.trim(),
      siteSubtitle: settings.siteSubtitle.trim(),
      siteUrl: siteUrl.replace(/\/$/, ''),
    }
    if (!payload.siteName) {
      toast(t('网站名不能为空'), 'error')
      return
    }
    await adminApi.updateSettings(payload)
    settings.siteName = payload.siteName
    settings.siteSubtitle = payload.siteSubtitle
    settings.siteUrl = payload.siteUrl
    appStore.setSiteInfo(payload.siteName, payload.siteSubtitle)
    toast(t('系统设置已保存'))
  } catch (e) {
    toast(errorText(e instanceof ApiError ? e.code : undefined), 'error')
  } finally {
    settingsSaving.value = false
  }
}

function loadFor(section: string) {
  if (section === 'template') loadTemplate()
  else if (section === 'rules') loadSysRules()
  else if (section === 'conversions') loadConversions()
  else if (section === 'settings') loadSettings()
}
onMounted(() => loadFor(sub.value))
watch(sub, (v) => loadFor(v))
watch(tplFormat, () => {
  if (sub.value === 'template') loadTemplate()
})

function sourceNames(c: AdminConversion): string {
  return (c.sourceSubscriptions || []).map((x) => x.name || t('已删除')).join('、')
}
</script>

<template>
  <div class="page" :style="{ maxWidth: '1000px' }">
    <div class="page-head">
      <div class="ttl">
        <div class="row gap-10">
          <h1>{{ t('管理设置') }}</h1>
          <Badge tone="info" icon="shield">{{ t('管理员') }}</Badge>
        </div>
        <div class="sub">{{ t('系统级配置，影响所有用户的输出订阅。') }}</div>
      </div>
    </div>

    <div class="segmented" :style="{ marginBottom: '22px' }">
      <button v-for="it in SUB" :key="it.id" :class="{ active: sub === it.id }" @click="sub = it.id as any">
        <Icon :name="it.icon" /><span>{{ t(it.label) }}</span>
      </button>
    </div>

    <!-- Template -->
    <div v-if="sub === 'template'" class="stack gap-16">
      <Banner tone="warning">
        {{ t('当前为系统输出模板，将影响') }}<strong>{{ t('所有用户') }}</strong>{{ t('的输出订阅。') }}
      </Banner>
      <div class="field">
        <label class="label">{{ t('目标平台') }}</label>
        <SelectInput v-model="tplFormat">
          <option value="clash_meta">Clash Meta / Mihomo / OpenClash</option>
          <option value="clash">Clash</option>
          <option value="sing_box">Sing-Box</option>
        </SelectInput>
        <div class="hint">{{ t('各平台模板独立保存，仅影响选择对应平台的输出订阅。') }}</div>
      </div>
      <div class="card">
        <div class="card-head">
          <h3>{{ tf('基础 {type} 输出模板', { type: tplFileType() }) }}</h3>
          <div class="row gap-8">
            <Button size="sm" variant="secondary" icon="checkCircle" :loading="tplBusy" @click="validateTemplate">{{ t('校验') }}</Button>
            <Button size="sm" variant="secondary" icon="eye" @click="openTplPreview">{{ t('预览') }}</Button>
          </div>
        </div>
        <div class="card-pad">
          <CodeEditor v-model="tplContent" :min-rows="16" @update:modelValue="tplValidation = null" />
          <div v-if="tplValidation" :style="{ marginTop: '14px' }">
            <Banner tone="accent" icon="checkCircle">{{ tf('校验通过：{type} 语法正确。', { type: tplFileType() }) }}</Banner>
          </div>
        </div>
      </div>
      <div class="row" :style="{ justifyContent: 'flex-end' }">
        <Button variant="primary" icon="check" @click="saveTemplate">{{ t('保存模板') }}</Button>
      </div>
      <Modal v-if="tplPreview" :title="t('模板预览')" :subtitle="t('使用示例节点生成')" size="wide" @close="tplPreview = false">
        <YamlView :code="tplPreviewYaml" :style="{ maxHeight: '480px' }" />
        <template #footer><Button variant="primary" @click="tplPreview = false">{{ t('关闭') }}</Button></template>
      </Modal>
    </div>

    <!-- System rules -->
    <div v-else-if="sub === 'rules'" class="stack gap-16">
      <Banner tone="info">
        {{ t('修改系统默认规则后，已选择系统默认规则的输出订阅') }}<strong>{{ t('下次刷新时生效') }}</strong>{{ '。' }}
      </Banner>
      <div class="card">
        <div class="card-head">
          <h3>{{ t('系统默认规则内容') }}</h3>
          <Button size="sm" variant="secondary" icon="checkCircle" @click="validateSysRules">{{ t('校验') }}</Button>
        </div>
        <div class="card-pad"><CodeEditor v-model="sysContent" :min-rows="14" /></div>
      </div>
      <div class="row" :style="{ justifyContent: 'flex-end' }">
        <Button variant="primary" icon="check" @click="saveSysRules">{{ t('保存规则') }}</Button>
      </div>
    </div>

    <!-- System conversions -->
    <div v-else-if="sub === 'conversions'">
      <div v-if="convLoading" class="card card-pad muted">{{ t('加载中…') }}</div>
      <div v-else class="card" :style="{ overflow: 'hidden' }">
        <table class="tbl">
          <thead>
            <tr>
              <th>{{ t('输出订阅') }}</th>
              <th>{{ t('所属用户') }}</th>
              <th>{{ t('节点数') }}</th>
              <th>{{ t('最近刷新') }}</th>
              <th>Token</th>
              <th>{{ t('状态') }}</th>
              <th>{{ t('操作') }}</th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="c in convItems" :key="c.id">
              <td><span :style="{ fontWeight: 560 }">{{ c.name }}</span></td>
              <td><Badge tone="neutral" icon="user">{{ c.user?.username || '—' }}</Badge></td>
              <td><span v-if="c.nodeCount">{{ c.nodeCount }}</span><span v-else class="faint">—</span></td>
              <td class="muted" :style="{ fontSize: '12.5px' }">{{ formatDateTime(c.lastRefreshAt) }}</td>
              <td><TokenBadge :expires-at="c.tokenExpiresAt" :status="c.tokenStatus" /></td>
              <td>
                <Badge v-if="c.lastErrorCode" tone="danger" dot>{{ t('错误') }}</Badge>
                <StatusBadge v-else status="ok" />
              </td>
              <td class="actions">
                <div class="row-actions">
                  <button class="icon-action" :title="t('查看详情')" @click="viewConv = c"><Icon name="eye" /></button>
                  <button class="icon-action" :title="t('重置 Token')" @click="resetConv = c"><Icon name="rotate" /></button>
                  <button class="icon-action danger" :title="t('删除')" @click="delConv = c"><Icon name="trash" /></button>
                </div>
              </td>
            </tr>
          </tbody>
        </table>
      </div>

      <Modal
        v-if="viewConv"
        :title="viewConv.name"
        :subtitle="tf('只读详情 · 所属用户 {owner}', { owner: viewConv.user?.username || '—' })"
        @close="viewConv = null"
      >
        <div class="stack gap-16">
          <div class="row gap-20">
            <KV :k="t('节点数量')">{{ viewConv.nodeCount || 0 }}</KV>
            <KV k="Token">{{ viewConv.tokenDisplay }}</KV>
            <KV :k="t('过期时间')">{{ viewConv.tokenExpiresAt ? formatDateTime(viewConv.tokenExpiresAt) : t('永不过期') }}</KV>
          </div>
          <div class="row gap-20">
            <KV :k="t('已选原始订阅')">{{ sourceNames(viewConv) }}</KV>
          </div>
          <div v-if="viewConv.lastErrorCode" class="stack gap-6">
            <div class="section-title">{{ t('最近错误') }}</div>
            <div class="mono" :style="{ fontSize: '12px', color: 'var(--danger-text)' }">
              {{ viewConv.lastErrorCode + ' — ' + errorText(viewConv.lastErrorCode) }}
            </div>
          </div>
        </div>
        <template #footer><Button variant="primary" @click="viewConv = null">{{ t('关闭') }}</Button></template>
      </Modal>

      <ConfirmDialog
        v-if="resetConv"
        :title="t('重置 Token')"
        danger
        :confirmText="t('确认重置')"
        :message="tf('确认重置「{name}」的 Token 吗？旧 Token 将立即失效。', { name: resetConv.name })"
        @close="resetConv = null"
        @confirm="confirmResetConv"
      />
      <ConfirmDialog
        v-if="delConv"
        :title="t('删除转换记录')"
        danger
        :confirmText="t('确认删除')"
        :message="tf('删除「{name}」后该订阅链接将立即失效，客户端无法继续自动更新。确认删除吗？', { name: delConv.name })"
        @close="delConv = null"
        @confirm="confirmDelConv"
      />
    </div>

    <!-- System settings -->
    <div v-else class="stack gap-18">
      <div class="card">
        <div class="card-head"><h3>{{ t('站点信息') }}</h3></div>
        <div class="card-pad" :style="{ paddingTop: 0, paddingBottom: '8px' }">
          <div class="setting-row">
            <div class="meta"><div class="t">{{ t('网站名') }}</div><div class="d">{{ t('显示在浏览器标题、登录页和应用侧栏。') }}</div></div>
            <div class="ctl" :style="{ width: '280px' }">
              <input class="input" type="text" maxlength="64" :value="settings.siteName" @input="setText('siteName', ($event.target as HTMLInputElement).value)" />
            </div>
          </div>
          <div class="setting-row">
            <div class="meta"><div class="t">{{ t('网站说明') }}</div><div class="d">{{ t('显示在登录页品牌下方，可留空。') }}</div></div>
            <div class="ctl" :style="{ width: '280px' }">
              <input class="input" type="text" maxlength="160" :value="settings.siteSubtitle" @input="setText('siteSubtitle', ($event.target as HTMLInputElement).value)" />
            </div>
          </div>
          <div class="setting-row">
            <div class="meta">
              <div class="t">{{ t('网站地址') }}</div>
              <div class="d">{{ t('用于生成订阅链接等外部地址；留空则使用当前访问地址。') }}</div>
            </div>
            <div class="ctl" :style="{ width: '280px' }">
              <input
                class="input"
                type="url"
                maxlength="255"
                :placeholder="currentOrigin"
                :value="settings.siteUrl"
                @input="setText('siteUrl', ($event.target as HTMLInputElement).value)"
              />
              <div class="faint" :style="{ marginTop: '6px', fontSize: '12px' }">{{ t('请输入包含 http:// 或 https:// 的域名或 IP，可带端口。') }}</div>
            </div>
          </div>
        </div>
      </div>

      <div class="card">
        <div class="card-head"><h3>{{ t('资源与限制') }}</h3></div>
        <div class="card-pad" :style="{ paddingTop: 0, paddingBottom: '8px' }">
          <div v-for="[key, label, desc, unit, min, max] in numRows" :key="key" class="setting-row">
            <div class="meta"><div class="t">{{ label }}</div><div class="d">{{ desc }}</div></div>
            <div class="ctl" :style="{ width: '150px' }">
              <div class="input-affix">
                <input
                  class="input"
                  type="number"
                  :min="min"
                  :max="max"
                  :value="settings[key] as number"
                  :style="{ paddingRight: unit ? '46px' : '12px' }"
                  @input="setNum(key, ($event.target as HTMLInputElement).value)"
                />
                <span v-if="unit" :style="{ position: 'absolute', right: '12px', fontSize: '12px', color: 'var(--text-tertiary)' }">{{ unit }}</span>
              </div>
            </div>
          </div>
        </div>
      </div>

      <div class="card">
        <div class="card-head"><h3>{{ t('行为开关') }}</h3></div>
        <div class="card-pad" :style="{ paddingTop: 0, paddingBottom: '8px' }">
          <div v-for="[key, label, desc] in toggleRows" :key="key" class="setting-row">
            <div class="meta"><div class="t">{{ label }}</div><div class="d">{{ desc }}</div></div>
            <div class="ctl">
              <Switch :modelValue="settings[key] as boolean" @update:modelValue="setBool(key, $event)" />
            </div>
          </div>
        </div>
      </div>

      <div class="row" :style="{ justifyContent: 'flex-end' }">
        <Button variant="primary" icon="check" :loading="settingsSaving" @click="saveSettings">{{ t('保存设置') }}</Button>
      </div>
    </div>

  </div>
</template>
