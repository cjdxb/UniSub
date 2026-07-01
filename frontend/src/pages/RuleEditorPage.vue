<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import Icon from '@/components/Icon.vue'
import Button from '@/components/ui/Button.vue'
import Field from '@/components/ui/Field.vue'
import TextInput from '@/components/ui/TextInput.vue'
import Banner from '@/components/ui/Banner.vue'
import Modal from '@/components/ui/Modal.vue'
import CodeEditor from '@/components/ui/CodeEditor.vue'
import YamlView from '@/components/ui/YamlView.vue'
import { t, tf, errorText } from '@/i18n'
import { rulesApi, ApiError, type RuleValidationError } from '@/api'
import { toast } from '@/composables/toast'

const route = useRoute()
const router = useRouter()
const ruleId = route.params.id as string | undefined
const mode = computed(() => (ruleId ? 'edit' : 'create'))

const DEFAULT_CONTENT = `# 订阅规则
proxy-groups:
  - name: 节点选择
    type: select
    proxies:
      - 自动选择
      - DIRECT
  - name: 自动选择
    type: url-test
    url: https://www.gstatic.com/generate_204
    interval: 300
rules:
  - GEOIP,CN,DIRECT
  - MATCH,节点选择`

const name = ref('')
const content = ref(DEFAULT_CONTENT)
const loading = ref(!!ruleId)
const busy = ref(false)
const validating = ref(false)
const validation = ref<{ ok: boolean; errors: RuleValidationError[] } | null>(null)
const preview = ref(false)
const previewYaml = ref('')

onMounted(async () => {
  if (!ruleId) return
  try {
    const r = await rulesApi.get(ruleId)
    name.value = r.name
    content.value = r.content || ''
  } catch (e) {
    toast(errorText(e instanceof ApiError ? e.code : undefined), 'error')
    router.replace({ name: 'rules' })
  } finally {
    loading.value = false
  }
})

function describeError(err: RuleValidationError): string {
  const loc = err.line ? `L${err.line}${err.column ? ':' + err.column : ''} · ` : ''
  return loc + errorText(undefined, err.messageKey)
}

async function validate(): Promise<boolean> {
  validating.value = true
  try {
    const res = await rulesApi.validate(content.value, ruleId)
    validation.value = { ok: res.valid, errors: res.errors || [] }
    return res.valid
  } catch (e) {
    toast(errorText(e instanceof ApiError ? e.code : undefined), 'error')
    return false
  } finally {
    validating.value = false
  }
}

async function openPreview() {
  try {
    const data = await rulesApi.preview(content.value, ruleId)
    previewYaml.value = data.yaml
    preview.value = true
  } catch (e) {
    toast(errorText(e instanceof ApiError ? e.code : undefined), 'error')
  }
}

async function save() {
  if (!name.value.trim()) {
    toast(t('请填写规则名'), 'error')
    return
  }
  busy.value = true
  try {
    const ok = await validate()
    if (!ok) {
      toast(t('校验未通过，请修正后再保存'), 'error')
      return
    }
    if (mode.value === 'create') await rulesApi.create(name.value.trim(), content.value)
    else await rulesApi.update(ruleId!, name.value.trim(), content.value)
    toast(t('规则已保存'))
    router.push({ name: 'rules' })
  } catch (e) {
    if (e instanceof ApiError && e.code === 'CONFIG_VALIDATION_FAILED') {
      toast(t('校验未通过，请修正后再保存'), 'error')
    } else {
      toast(errorText(e instanceof ApiError ? e.code : undefined), 'error')
    }
  } finally {
    busy.value = false
  }
}
</script>

<template>
  <div class="page" :style="{ maxWidth: '900px' }">
    <div class="row gap-8" :style="{ marginBottom: '18px' }">
      <button class="btn btn-ghost btn-sm" @click="router.push({ name: 'rules' })">
        <Icon name="arrowLeft" /><span>{{ t('返回规则列表') }}</span>
      </button>
    </div>
    <div class="page-head" :style="{ marginBottom: '20px' }">
      <div class="ttl"><h1>{{ mode === 'create' ? t('新建规则') : t('编辑规则') }}</h1></div>
    </div>

    <div v-if="loading" class="card card-pad muted">{{ t('加载中…') }}</div>

    <template v-else>
      <div class="card card-pad" :style="{ marginBottom: '16px' }">
        <Field :label="t('规则名')" required>
          <TextInput :placeholder="t('例如：我的常用规则')" v-model="name" />
        </Field>
      </div>

      <div class="card">
        <div class="card-head">
          <h3>{{ t('规则内容') }}</h3>
          <div class="row gap-8">
            <Button size="sm" variant="secondary" icon="checkCircle" :loading="validating" @click="validate">{{ t('校验') }}</Button>
            <Button size="sm" variant="secondary" icon="eye" @click="openPreview">{{ t('预览') }}</Button>
          </div>
        </div>
        <div class="card-pad">
          <CodeEditor v-model="content" :min-rows="16" @update:modelValue="validation = null" />
          <div v-if="validation" :style="{ marginTop: '14px' }">
            <Banner v-if="validation.ok" tone="accent" icon="checkCircle">
              {{ t('校验通过：YAML 语法正确，策略组引用完整。') }}
            </Banner>
            <div v-else class="banner banner-danger" :style="{ alignItems: 'flex-start' }">
              <Icon name="alertCircle" />
              <div>
                <div :style="{ fontWeight: 640, marginBottom: '6px' }">{{ tf('校验失败（{n} 个错误）', { n: validation.errors.length }) }}</div>
                <ul :style="{ margin: 0, paddingLeft: '18px', lineHeight: 1.7 }">
                  <li v-for="(e, i) in validation.errors" :key="i">{{ describeError(e) }}</li>
                </ul>
              </div>
            </div>
          </div>
        </div>
      </div>

      <div class="row between" :style="{ marginTop: '20px' }">
        <Button variant="ghost" @click="router.push({ name: 'rules' })">{{ t('取消') }}</Button>
        <Button variant="primary" :loading="busy" @click="save">{{ t('保存规则') }}</Button>
      </div>
    </template>

    <Modal v-if="preview" :title="t('规则预览')" :subtitle="t('使用示例节点生成的完整 YAML')" size="wide" @close="preview = false">
      <YamlView :code="previewYaml" :style="{ maxHeight: '480px' }" />
      <template #footer>
        <Button variant="primary" @click="preview = false">{{ t('关闭') }}</Button>
      </template>
    </Modal>
  </div>
</template>
