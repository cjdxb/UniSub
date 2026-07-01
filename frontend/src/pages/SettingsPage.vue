<script setup lang="ts">
import { onMounted, reactive, ref } from 'vue'
import Icon from '@/components/Icon.vue'
import Button from '@/components/ui/Button.vue'
import Field from '@/components/ui/Field.vue'
import TextInput from '@/components/ui/TextInput.vue'
import SelectInput from '@/components/ui/SelectInput.vue'
import Switch from '@/components/ui/Switch.vue'
import Banner from '@/components/ui/Banner.vue'
import TagInput from '@/components/ui/TagInput.vue'
import { t, errorText } from '@/i18n'
import { rulesApi, userSettingsApi, ApiError, type Rule, type UserSettings } from '@/api'
import { toast } from '@/composables/toast'
import { useAppStore } from '@/stores/app'

const app = useAppStore()
const rules = ref<Rule[]>([])
const loading = ref(true)
const saving = ref(false)

const s = reactive<UserSettings>({
  locale: 'zh-CN',
  defaultRuleId: null,
  defaultAutoRenameNodes: false,
  filterKeywords: [],
  keepKeywords: [],
  renameRules: [],
  removeEmoji: false,
  removeMultiplier: false,
  removeInfoNodes: false,
})

// add-rename-rule row state
const adding = ref(false)
const matchDraft = ref('')
const repDraft = ref('')

onMounted(async () => {
  try {
    const [rs, us] = await Promise.all([rulesApi.list(), userSettingsApi.get()])
    rules.value = rs.items
    Object.assign(s, us)
  } catch (e) {
    toast(errorText(e instanceof ApiError ? e.code : undefined), 'error')
  } finally {
    loading.value = false
  }
})

function addRename() {
  if (!matchDraft.value.trim()) return
  s.renameRules.push({ pattern: matchDraft.value.trim(), replacement: repDraft.value.trim(), type: 'wildcard' })
  matchDraft.value = ''
  repDraft.value = ''
  adding.value = false
}
function removeRename(i: number) {
  s.renameRules.splice(i, 1)
}

async function save() {
  saving.value = true
  try {
    await userSettingsApi.update({ ...s })
    app.applyUserLocale(s.locale)
    toast(t('设置已保存'))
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
        <h1>{{ t('用户设置') }}</h1>
        <div class="sub">{{ t('这些设置仅对你自己的订阅转换生效。') }}</div>
      </div>
      <div class="page-actions">
        <Button variant="primary" icon="check" :loading="saving" @click="save">{{ t('保存设置') }}</Button>
      </div>
    </div>

    <div v-if="loading" class="card card-pad muted">{{ t('加载中…') }}</div>

    <template v-else>
      <!-- Defaults -->
      <div class="card" :style="{ marginBottom: '18px' }">
        <div class="card-head">
          <div class="row gap-10">
            <div class="grp-ico"><Icon name="sliders" :style="{ width: '16px', height: '16px' }" /></div>
            <div class="stack">
              <h3>{{ t('订阅默认值') }}</h3>
              <span class="faint" :style="{ fontSize: '12px' }">{{ t('新建输出订阅时的预设值') }}</span>
            </div>
          </div>
        </div>
        <div class="card-pad">
          <div class="setting-row" :style="{ paddingTop: '4px' }">
            <div class="meta">
              <div class="t">{{ t('默认订阅规则') }}</div>
              <div class="d">{{ t('新建输出订阅时预选的规则。') }}</div>
            </div>
            <div class="ctl" :style="{ width: '240px' }">
              <SelectInput :modelValue="s.defaultRuleId || ''" @update:modelValue="s.defaultRuleId = $event || null">
                <option v-for="r in rules" :key="r.id" :value="r.id">{{ r.name }}</option>
              </SelectInput>
            </div>
          </div>
          <div class="setting-row">
            <div class="meta">
              <div class="t">{{ t('默认启用自动重命名节点') }}</div>
              <div class="d">{{ t('新建输出订阅时「自动重命名节点」开关的初始状态。') }}</div>
            </div>
            <div class="ctl"><Switch v-model="s.defaultAutoRenameNodes" /></div>
          </div>
          <div class="setting-row" :style="{ paddingBottom: '4px' }">
            <div class="meta">
              <div class="t">{{ t('界面语言') }}</div>
              <div class="d">{{ t('保存后将作为你的默认界面语言。') }}</div>
            </div>
            <div class="ctl" :style="{ width: '180px' }">
              <SelectInput v-model="s.locale">
                <option value="zh-CN">简体中文</option>
                <option value="en">English</option>
              </SelectInput>
            </div>
          </div>
        </div>
      </div>

      <!-- Filtering -->
      <div class="card" :style="{ marginBottom: '18px' }">
        <div class="card-head">
          <div class="row gap-10">
            <div class="grp-ico"><Icon name="filter" :style="{ width: '16px', height: '16px' }" /></div>
            <div class="stack">
              <h3>{{ t('节点过滤') }}</h3>
              <span class="faint" :style="{ fontSize: '12px' }">{{ t('按关键词排除或保留节点') }}</span>
            </div>
          </div>
        </div>
        <div class="card-pad">
          <div class="stack gap-20">
            <Field :label="t('排除关键词')" :hint="t('名称包含任一关键词的节点将被排除。回车或逗号分隔添加，最多 50 个。')">
              <TagInput v-model="s.filterKeywords" :placeholder="t('输入关键词后回车，如「流量」「到期」')" />
            </Field>
            <Field :label="t('保留关键词')" :hint="t('若配置，则只保留名称包含任一保留关键词的节点。')">
              <TagInput v-model="s.keepKeywords" :placeholder="t('输入关键词后回车，如「香港」「日本」')" />
            </Field>
            <Banner tone="info">
              {{ t('当同一节点同时命中排除与保留关键词时，') }}<strong>{{ t('保留优先') }}</strong>{{ t('，该节点会被保留。') }}
            </Banner>
          </div>
        </div>
      </div>

      <!-- Renaming -->
      <div class="card" :style="{ marginBottom: '18px' }">
        <div class="card-head">
          <div class="row gap-10">
            <div class="grp-ico"><Icon name="tag" :style="{ width: '16px', height: '16px' }" /></div>
            <div class="stack">
              <h3>{{ t('节点重命名') }}</h3>
              <span class="faint" :style="{ fontSize: '12px' }">{{ t('按规则清洗并统一节点名称') }}</span>
            </div>
          </div>
        </div>
        <div class="card-pad">
          <div class="stack gap-10">
            <div class="stack gap-8">
              <div
                v-for="(r, i) in s.renameRules"
                :key="i"
                class="row gap-10"
                :style="{ padding: '9px 12px', border: '1px solid var(--border)', borderRadius: 'var(--r-sm)' }"
              >
                <span class="mono" :style="{ fontSize: '12.5px', flex: 1 }">{{ r.pattern }}</span>
                <Icon name="arrowRight" :style="{ width: '15px', height: '15px', color: 'var(--text-tertiary)', flex: 'none' }" />
                <span class="mono" :style="{ fontSize: '12.5px', flex: 1 }">
                  <span v-if="r.replacement">{{ r.replacement }}</span>
                  <span v-else class="faint">{{ t('（清空）') }}</span>
                </span>
                <button class="icon-action danger" @click="removeRename(i)"><Icon name="trash" /></button>
              </div>
            </div>
            <div
              v-if="adding"
              class="row gap-10"
              :style="{ padding: '9px 12px', border: '1px dashed var(--border-strong)', borderRadius: 'var(--r-sm)' }"
            >
              <TextInput mono :placeholder="t('匹配模式，支持 *')" v-model="matchDraft" :style="{ height: '32px' }" />
              <Icon name="arrowRight" :style="{ width: '15px', height: '15px', color: 'var(--text-tertiary)', flex: 'none' }" />
              <TextInput mono :placeholder="t('替换为')" v-model="repDraft" @enter="addRename" :style="{ height: '32px' }" />
              <Button size="sm" variant="primary" @click="addRename">{{ t('确认') }}</Button>
              <Button size="sm" variant="ghost" @click="adding = false">{{ t('取消') }}</Button>
            </div>
            <button v-else class="btn btn-secondary btn-sm" :style="{ alignSelf: 'flex-start' }" @click="adding = true">
              <Icon name="plus" /><span>{{ t('添加规则') }}</span>
            </button>
          </div>
        </div>
      </div>

      <!-- Cleanup -->
      <div class="card" :style="{ marginBottom: '18px' }">
        <div class="card-head">
          <div class="row gap-10">
            <div class="grp-ico"><Icon name="sparkle" :style="{ width: '16px', height: '16px' }" /></div>
            <div class="stack"><h3>{{ t('节点清洗') }}</h3></div>
          </div>
        </div>
        <div class="card-pad">
          <div class="stack">
            <div class="setting-row">
              <div class="meta">
                <div class="t">{{ t('移除 Emoji') }}</div>
                <div class="d">{{ t('移除节点名称中的 Emoji 表情。') }}</div>
              </div>
              <div class="ctl"><Switch v-model="s.removeEmoji" /></div>
            </div>
            <div class="setting-row">
              <div class="meta">
                <div class="t">{{ t('移除倍率信息') }}</div>
                <div class="d">{{ t('移除如 x1.5、2x 等倍率标记。') }}</div>
              </div>
              <div class="ctl"><Switch v-model="s.removeMultiplier" /></div>
            </div>
            <div class="setting-row">
              <div class="meta">
                <div class="t">{{ t('移除套餐 / 流量 / 到期节点') }}</div>
                <div class="d">{{ t('过滤名称含「流量」「到期」等信息的非节点项。') }}</div>
              </div>
              <div class="ctl"><Switch v-model="s.removeInfoNodes" /></div>
            </div>
          </div>
        </div>
      </div>

      <div class="row" :style="{ justifyContent: 'flex-end', marginTop: '4px' }">
        <Button variant="primary" icon="check" :loading="saving" @click="save">{{ t('保存设置') }}</Button>
      </div>
    </template>
  </div>
</template>

<style scoped>
.grp-ico {
  width: 32px;
  height: 32px;
  border-radius: 9px;
  background: var(--accent-soft);
  color: var(--accent-text);
  display: grid;
  place-items: center;
  flex: none;
}
</style>
