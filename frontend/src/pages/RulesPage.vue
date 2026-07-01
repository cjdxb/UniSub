<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'
import { useRouter } from 'vue-router'
import Icon from '@/components/Icon.vue'
import Button from '@/components/ui/Button.vue'
import Field from '@/components/ui/Field.vue'
import TextInput from '@/components/ui/TextInput.vue'
import Badge from '@/components/ui/Badge.vue'
import Modal from '@/components/ui/Modal.vue'
import ConfirmDialog from '@/components/ui/ConfirmDialog.vue'
import Banner from '@/components/ui/Banner.vue'
import YamlView from '@/components/ui/YamlView.vue'
import CopyRuleModal from '@/components/CopyRuleModal.vue'
import { t, tf, errorText } from '@/i18n'
import {
  rulesApi,
  userSettingsApi,
  ApiError,
  type Rule,
  type UserSettings,
} from '@/api'
import { toast } from '@/composables/toast'
import { formatDate } from '@/utils/format'

const router = useRouter()
const items = ref<Rule[]>([])
const loading = ref(true)
const settings = ref<UserSettings | null>(null)

const viewing = ref<Rule | null>(null)
const copying = ref<{ name: string; from?: Rule } | null>(null)
const del = ref<Rule | null>(null)
const ruleInUse = ref<{ rule: Rule; conversions: { id: string; name: string }[] } | null>(null)

const defaultRuleId = computed(() => settings.value?.defaultRuleId || items.value.find((r) => r.isDefault)?.id)

async function load() {
  loading.value = true
  try {
    const [rs, us] = await Promise.all([rulesApi.list(), userSettingsApi.get().catch(() => null)])
    items.value = rs.items
    settings.value = us
  } catch (e) {
    toast(errorText(e instanceof ApiError ? e.code : undefined), 'error')
  } finally {
    loading.value = false
  }
}
onMounted(load)

async function view(r: Rule) {
  try {
    viewing.value = await rulesApi.get(r.id)
  } catch (e) {
    toast(errorText(e instanceof ApiError ? e.code : undefined), 'error')
  }
}

async function setDefault(r: Rule) {
  if (!settings.value) {
    settings.value = await userSettingsApi.get().catch(() => null)
  }
  if (!settings.value) return
  try {
    await userSettingsApi.update({ ...settings.value, defaultRuleId: r.id })
    settings.value.defaultRuleId = r.id
    toast(t('已设为默认规则'))
    await load()
  } catch (e) {
    toast(errorText(e instanceof ApiError ? e.code : undefined), 'error')
  }
}

async function confirmCopy(name: string) {
  if (!copying.value) return
  try {
    // copy-default covers the system default rule; for any rule we clone its content.
    let created: Rule
    if (copying.value.from && !copying.value.from.isSystem && copying.value.from.content) {
      created = await rulesApi.create(name, copying.value.from.content)
    } else {
      created = await rulesApi.copyDefault(name)
    }
    copying.value = null
    router.push({ name: 'rule-edit', params: { id: created.id } })
  } catch (e) {
    toast(errorText(e instanceof ApiError ? e.code : undefined), 'error')
  }
}

async function confirmDelete() {
  if (!del.value) return
  const rule = del.value
  try {
    await rulesApi.remove(rule.id)
    toast(t('规则已删除'))
    del.value = null
    await load()
  } catch (e) {
    del.value = null
    if (e instanceof ApiError && e.code === 'RULE_IN_USE') {
      const convs = (e.details?.conversions as { id: string; name: string }[]) || []
      ruleInUse.value = { rule, conversions: convs }
    } else {
      toast(errorText(e instanceof ApiError ? e.code : undefined), 'error')
    }
  }
}
</script>

<template>
  <div class="page">
    <div class="page-head">
      <div class="ttl">
        <h1>{{ t('订阅规则') }}</h1>
        <div class="sub">{{ t('管理分流规则与策略组。规则仅对你自己的订阅转换生效。') }}</div>
      </div>
      <div class="page-actions">
        <Button variant="secondary" icon="copy" @click="copying = { name: t('系统默认规则 - 副本') }">{{ t('复制系统规则') }}</Button>
        <Button variant="primary" icon="plus" @click="router.push({ name: 'rule-new' })">{{ t('新建规则') }}</Button>
      </div>
    </div>

    <div v-if="loading" class="card card-pad muted">{{ t('加载中…') }}</div>

    <div v-else class="card" :style="{ overflow: 'hidden' }">
      <table class="tbl">
        <thead>
          <tr>
            <th>{{ t('规则名') }}</th>
            <th>{{ t('类型') }}</th>
            <th>{{ t('创建时间') }}</th>
            <th>{{ t('操作') }}</th>
          </tr>
        </thead>
        <tbody>
          <tr v-for="r in items" :key="r.id">
            <td>
              <div class="row gap-10">
                <div
                  :style="{
                    width: '30px', height: '30px', borderRadius: '8px',
                    background: r.isSystem ? 'var(--surface-2)' : 'var(--accent-soft)',
                    color: r.isSystem ? 'var(--text-tertiary)' : 'var(--accent-text)',
                    display: 'grid', placeItems: 'center', flex: 'none',
                  }"
                >
                  <Icon :name="r.isSystem ? 'lock' : 'rules'" :style="{ width: '15px', height: '15px' }" />
                </div>
                <div class="row gap-8">
                  <span :style="{ fontWeight: 560 }">{{ r.name }}</span>
                  <Badge v-if="r.id === defaultRuleId" tone="success" icon="star">{{ t('默认') }}</Badge>
                </div>
              </div>
            </td>
            <td>
              <Badge v-if="r.isSystem" tone="info">{{ t('系统默认') }}</Badge>
              <Badge v-else tone="neutral">{{ t('自定义') }}</Badge>
            </td>
            <td class="muted" :style="{ fontSize: '12.5px' }">{{ formatDate(r.createdAt) }}</td>
            <td class="actions">
              <div class="row-actions">
                <button class="icon-action" :title="t('查看')" @click="view(r)"><Icon name="eye" /></button>
                <button
                  v-if="r.isSystem"
                  class="icon-action"
                  :title="t('复制为我的规则')"
                  @click="copying = { name: r.name + t(' - 副本'), from: r }"
                >
                  <Icon name="copy" />
                </button>
                <template v-else>
                  <button class="icon-action" :title="t('编辑')" @click="router.push({ name: 'rule-edit', params: { id: r.id } })"><Icon name="pencil" /></button>
                  <button v-if="r.id !== defaultRuleId" class="icon-action" :title="t('设为默认')" @click="setDefault(r)"><Icon name="star" /></button>
                  <button class="icon-action danger" :title="t('删除')" @click="del = r"><Icon name="trash" /></button>
                </template>
              </div>
            </td>
          </tr>
        </tbody>
      </table>
    </div>

    <!-- View rule -->
    <Modal
      v-if="viewing"
      :title="viewing.name"
      :subtitle="viewing.isSystem ? t('系统默认规则（只读）') : t('规则内容')"
      size="wide"
      @close="viewing = null"
    >
      <YamlView :code="viewing.content || ''" :style="{ maxHeight: '480px' }" />
      <template #footer>
        <Button
          v-if="viewing.isSystem"
          variant="secondary"
          icon="copy"
          @click="((copying = { name: viewing.name + t(' - 副本'), from: viewing }), (viewing = null))"
        >
          {{ t('复制为我的规则') }}
        </Button>
        <Button variant="primary" @click="viewing = null">{{ t('关闭') }}</Button>
      </template>
    </Modal>

    <!-- Copy modal -->
    <CopyRuleModal v-if="copying" :initial="copying.name" @close="copying = null" @confirm="confirmCopy" />

    <!-- Delete confirm -->
    <ConfirmDialog
      v-if="del"
      :title="t('删除规则')"
      danger
      :confirmText="t('确认删除')"
      :message="tf('确认删除规则「{name}」吗？此操作无法恢复。', { name: del.name })"
      @close="del = null"
      @confirm="confirmDelete"
    />

    <!-- Rule in use -->
    <Modal v-if="ruleInUse" :title="t('无法删除规则')" @close="ruleInUse = null">
      <div class="stack gap-14">
        <Banner tone="warning">
          {{ t('该规则正在被 ') }}<strong>{{ ruleInUse.conversions.length + t(' 条') }}</strong>{{ t(' 输出订阅使用，请先将这些输出订阅迁移到其他规则后再删除。') }}
        </Banner>
        <div class="stack gap-8">
          <div class="section-title">{{ t('受影响的输出订阅') }}</div>
          <div
            v-for="c in ruleInUse.conversions"
            :key="c.id"
            class="row between"
            :style="{ padding: '10px 12px', border: '1px solid var(--border)', borderRadius: 'var(--r-sm)' }"
          >
            <span :style="{ fontWeight: 540 }">{{ c.name }}</span>
            <span class="btn btn-ghost btn-sm" @click="router.push({ name: 'conversion-detail', params: { id: c.id } })">
              {{ t('去迁移') }}<Icon name="arrowRight" />
            </span>
          </div>
        </div>
      </div>
      <template #footer>
        <Button variant="primary" @click="ruleInUse = null">{{ t('我知道了') }}</Button>
      </template>
    </Modal>
  </div>
</template>
