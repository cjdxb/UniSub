<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'
import { useRouter } from 'vue-router'
import Icon from '@/components/Icon.vue'
import Button from '@/components/ui/Button.vue'
import Field from '@/components/ui/Field.vue'
import TextInput from '@/components/ui/TextInput.vue'
import SelectInput from '@/components/ui/SelectInput.vue'
import Switch from '@/components/ui/Switch.vue'
import Badge from '@/components/ui/Badge.vue'
import Banner from '@/components/ui/Banner.vue'
import EmptyState from '@/components/ui/EmptyState.vue'
import { t, errorText } from '@/i18n'
import {
  sourcesApi,
  rulesApi,
  conversionsApi,
  userSettingsApi,
  ApiError,
  type SourceSubscription,
  type Rule,
  type OutputFormat,
} from '@/api'
import { toast } from '@/composables/toast'

const router = useRouter()

const sources = ref<SourceSubscription[]>([])
const rules = ref<Rule[]>([])
const loading = ref(true)

const step = ref(1)
const name = ref('')
const sel = ref<string[]>([])
const ruleId = ref<string>('')
const autoRename = ref(false)
const outputFormat = ref<OutputFormat>('clash_meta')
const nameErr = ref('')
const converting = ref(false)

const noSources = computed(() => sources.value.length === 0)
const canNext = computed(() => !!name.value.trim() && sel.value.length > 0)

function statusErr(s: SourceSubscription) {
  return !!s.lastErrorCode
}

onMounted(async () => {
  try {
    const [srcs, rs] = await Promise.all([sourcesApi.list(), rulesApi.list()])
    sources.value = srcs.items
    rules.value = rs.items
    try {
      const us = await userSettingsApi.get()
      ruleId.value = us.defaultRuleId || rules.value.find((r) => r.isDefault)?.id || rules.value[0]?.id || ''
      autoRename.value = us.defaultAutoRenameNodes
    } catch {
      ruleId.value = rules.value.find((r) => r.isDefault)?.id || rules.value[0]?.id || ''
    }
  } catch (e) {
    toast(errorText(e instanceof ApiError ? e.code : undefined), 'error')
  } finally {
    loading.value = false
  }
})

function toggle(id: string) {
  sel.value = sel.value.includes(id) ? sel.value.filter((x) => x !== id) : [...sel.value, id]
}

function sourceName(id: string) {
  return sources.value.find((s) => s.id === id)?.name || id
}
function ruleName(id: string) {
  return rules.value.find((r) => r.id === id)?.name || '—'
}
function outputFormatName(value: OutputFormat) {
  return {
    clash: 'Clash',
    clash_meta: 'Clash Meta / Mihomo / OpenClash',
    sing_box: 'Sing-Box',
  }[value]
}

function next() {
  if (!name.value.trim()) {
    nameErr.value = t('请填写输出订阅名')
    return
  }
  if (!sel.value.length) {
    toast(t('请至少选择一个原始订阅'), 'error')
    return
  }
  step.value = 2
}

const hasErrSource = computed(() => sel.value.some((id) => sources.value.find((s) => s.id === id)?.lastErrorCode))

async function convert() {
  converting.value = true
  try {
    const res = await conversionsApi.create({
      name: name.value.trim(),
      sourceIds: sel.value,
      ruleId: ruleId.value || null,
      autoRenameNodes: autoRename.value,
      outputFormat: outputFormat.value,
    })
    router.replace({ name: 'conversion-detail', params: { id: res.conversionId }, query: { created: '1' } })
  } catch (e) {
    toast(errorText(e instanceof ApiError ? e.code : undefined), 'error')
    converting.value = false
  }
}
</script>

<template>
  <div class="page" :style="{ maxWidth: '720px' }">
    <div v-if="converting" class="fullload">
      <span class="spinner lg" />
      <div class="txt">{{ t('正在拉取、解析并生成配置…') }}</div>
    </div>

    <div class="row gap-8" :style="{ marginBottom: '18px' }">
      <button class="btn btn-ghost btn-sm" @click="router.push({ name: 'conversions' })">
        <Icon name="arrowLeft" /><span>{{ t('返回列表') }}</span>
      </button>
    </div>
    <div class="page-head" :style="{ marginBottom: '20px' }">
      <div class="ttl"><h1>{{ t('新建输出订阅') }}</h1></div>
    </div>

    <!-- Stepper -->
    <div class="row gap-8">
      <template v-for="(s, i) in [['1', t('基本配置')], ['2', t('确认并转换')]]" :key="s[0]">
        <div class="row gap-8">
          <div
            :style="{
              width: '26px', height: '26px', borderRadius: '50%', display: 'grid', placeItems: 'center',
              fontSize: '12.5px', fontWeight: 640,
              background: step >= i + 1 ? 'var(--accent)' : 'var(--surface-2)',
              color: step >= i + 1 ? 'var(--text-onAccent)' : 'var(--text-tertiary)',
              border: '1px solid ' + (step >= i + 1 ? 'var(--accent)' : 'var(--border)'),
            }"
          >
            <Icon v-if="step > i + 1" name="check" :style="{ width: '14px', height: '14px' }" />
            <span v-else>{{ s[0] }}</span>
          </div>
          <span :style="{ fontSize: '13px', fontWeight: step === i + 1 ? 600 : 500, color: step === i + 1 ? 'var(--text)' : 'var(--text-tertiary)' }">{{ s[1] }}</span>
        </div>
        <div v-if="i < 1" :style="{ width: '40px', height: '1px', background: 'var(--border-strong)' }" />
      </template>
    </div>

    <div v-if="loading" class="card card-pad muted" :style="{ marginTop: '18px' }">{{ t('加载中…') }}</div>

    <div v-else-if="noSources" class="card" :style="{ marginTop: '18px' }">
      <EmptyState
        icon="inbox"
        :title="t('还没有原始订阅')"
        :desc="t('请先前往「原始订阅」页添加机场订阅，然后再创建输出订阅。')"
      >
        <template #action>
          <Button variant="primary" iconRight="arrowRight" @click="router.push({ name: 'sources' })">
            {{ t('去添加原始订阅') }}
          </Button>
        </template>
      </EmptyState>
    </div>

    <!-- Step 1 -->
    <div v-else-if="step === 1" class="card card-pad" :style="{ marginTop: '18px' }">
      <div class="stack gap-20">
        <Field :label="t('输出订阅名')" required :error="nameErr">
          <TextInput :placeholder="t('例如：主力合并订阅')" v-model="name" :invalid="!!nameErr" @update:modelValue="nameErr = ''" />
        </Field>

        <div class="field">
          <label class="label">
            <span>{{ t('选择原始订阅') }}</span><span class="req">*</span>
            <span class="faint" :style="{ fontWeight: 400, marginLeft: 'auto', fontSize: '12px' }">{{ t('已选 ') + sel.length + t(' 个') }}</span>
          </label>
          <div class="stack gap-8">
            <div
              v-for="s in sources"
              :key="s.id"
              class="checkitem"
              :class="{ sel: sel.includes(s.id) }"
              @click="toggle(s.id)"
            >
              <div class="checkbox"><Icon name="check" /></div>
              <div class="stack grow">
                <span :style="{ fontWeight: 540 }">{{ s.name }}</span>
                <span class="faint" :style="{ fontSize: '11.5px' }">
                  {{ statusErr(s) ? (t('最近拉取失败 · ') + (s.lastErrorCode || t('错误'))) : (s.lastFetchAt || t('从未拉取')) }}
                </span>
              </div>
              <Badge v-if="statusErr(s)" tone="warning" icon="alert">{{ t('拉取失败') }}</Badge>
            </div>
          </div>
        </div>

        <div class="row gap-16" :style="{ alignItems: 'flex-start' }">
          <div class="field grow">
            <label class="label">{{ t('选择规则') }}</label>
            <SelectInput v-model="ruleId">
              <option v-for="r in rules" :key="r.id" :value="r.id">
                {{ r.name + (r.isDefault ? t('（默认）') : '') + (r.isSystem ? t(' · 系统') : '') }}
              </option>
            </SelectInput>
          </div>
        </div>

        <Field
          :label="t('目标平台')"
          required
          :hint="outputFormat === 'sing_box'
            ? t('生成 Sing-Box JSON 配置，并自动转换可兼容的分流规则。')
            : outputFormat === 'clash'
              ? t('生成传统 Clash YAML；不兼容的 VLESS 等节点会被过滤。')
              : t('生成 Clash Meta / Mihomo YAML，支持 VLESS、Reality 等扩展。')"
        >
          <SelectInput v-model="outputFormat">
            <option value="clash_meta">Clash Meta / Mihomo / OpenClash</option>
            <option value="clash">Clash</option>
            <option value="sing_box">Sing-Box</option>
          </SelectInput>
        </Field>

        <div class="setting-row" :style="{ borderTop: '1px solid var(--border)', paddingBottom: 0 }">
          <div class="meta">
            <div class="t">{{ t('自动重命名节点') }}</div>
            <div class="d">{{ t('开启后节点名称统一为「订阅名-节点名称」格式。') }}</div>
          </div>
          <div class="ctl"><Switch v-model="autoRename" /></div>
        </div>
      </div>

      <div class="row between" :style="{ marginTop: '22px' }">
        <Button variant="ghost" @click="router.push({ name: 'conversions' })">{{ t('取消') }}</Button>
        <Button variant="primary" iconRight="arrowRight" :disabled="!canNext" @click="next">{{ t('下一步') }}</Button>
      </div>
    </div>

    <!-- Step 2 -->
    <div v-else class="card card-pad" :style="{ marginTop: '18px' }">
      <h3 :style="{ fontSize: '15px', fontWeight: 620, marginBottom: '4px' }">{{ t('确认配置') }}</h3>
      <p class="muted" :style="{ fontSize: '13px', marginBottom: '18px' }">{{ t('请确认以下配置，点击「开始转换」生成订阅。') }}</p>
      <div class="stack" :style="{ border: '1px solid var(--border)', borderRadius: 'var(--r-md)', overflow: 'hidden' }">
        <div class="row between summary-row"><span class="muted">{{ t('输出订阅名') }}</span><div>{{ name }}</div></div>
        <div class="row between summary-row">
          <span class="muted">{{ t('原始订阅') }}</span>
          <div class="row gap-6 wrap" :style="{ justifyContent: 'flex-end' }">
            <Badge v-for="id in sel" :key="id" tone="neutral">{{ sourceName(id) }}</Badge>
          </div>
        </div>
        <div class="row between summary-row"><span class="muted">{{ t('使用规则') }}</span><div>{{ ruleName(ruleId) }}</div></div>
        <div class="row between summary-row"><span class="muted">{{ t('目标平台') }}</span><div>{{ outputFormatName(outputFormat) }}</div></div>
        <div class="row between summary-row">
          <span class="muted">{{ t('自动重命名') }}</span>
          <div><Badge :tone="autoRename ? 'success' : 'neutral'">{{ autoRename ? t('已开启') : t('已关闭') }}</Badge></div>
        </div>
      </div>

      <div v-if="hasErrSource" :style="{ marginTop: '16px' }">
        <Banner tone="warning">{{ t('所选订阅中有最近拉取失败的项，转换可能不成功。') }}</Banner>
      </div>

      <div class="row between" :style="{ marginTop: '22px' }">
        <Button variant="ghost" icon="arrowLeft" @click="step = 1">{{ t('上一步') }}</Button>
        <Button variant="primary" icon="zap" @click="convert">{{ t('开始转换') }}</Button>
      </div>
    </div>
  </div>
</template>

<style scoped>
.summary-row {
  padding: 13px 16px;
  border-bottom: 1px solid var(--border);
  gap: 18px;
  font-size: 13.5px;
  font-weight: 500;
}
.summary-row:last-child {
  border-bottom: none;
}
.summary-row > div {
  text-align: right;
}
</style>
