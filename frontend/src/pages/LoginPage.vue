<script setup lang="ts">
import { reactive, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import AuthShell from '@/components/AuthShell.vue'
import Button from '@/components/ui/Button.vue'
import Field from '@/components/ui/Field.vue'
import TextInput from '@/components/ui/TextInput.vue'
import Banner from '@/components/ui/Banner.vue'
import { t, errorText } from '@/i18n'
import { ApiError } from '@/api'
import { useAuthStore } from '@/stores/auth'
import { useAppStore } from '@/stores/app'

const router = useRouter()
const route = useRoute()
const auth = useAuthStore()
const app = useAppStore()

const form = reactive({ username: '', pw: '' })
const err = ref('')
const busy = ref(false)

async function submit() {
  err.value = ''
  if (!form.username || !form.pw) {
    err.value = t('请输入用户名和密码')
    return
  }
  busy.value = true
  try {
    const user = await auth.login(form.username, form.pw)
    app.applyUserLocale(user.locale)
    const redirect = route.query.redirect as string | undefined
    router.replace(redirect || { name: 'conversions' })
  } catch (e) {
    err.value = errorText(e instanceof ApiError ? e.code : undefined)
  } finally {
    busy.value = false
  }
}
</script>

<template>
  <AuthShell>
    <div class="card" :style="{ padding: '28px' }">
      <h2 :style="{ fontSize: '19px', fontWeight: 660, letterSpacing: '-0.02em' }">{{ t('登录') }}</h2>
      <p class="muted" :style="{ fontSize: '13px', marginTop: '6px', marginBottom: '20px' }">
        {{ t('登录后即可管理订阅与转换配置。') }}
      </p>
      <div v-if="app.initialized === false" :style="{ marginBottom: '16px' }">
        <Banner tone="warning">{{ t('系统尚未初始化，请管理员在服务器上运行 `uv run flask --app run init-admin` 命令完成初始化。') }}</Banner>
      </div>
      <div v-if="err" :style="{ marginBottom: '16px' }"><Banner tone="danger">{{ err }}</Banner></div>
      <div class="stack gap-16">
        <Field :label="t('用户名')" required>
          <TextInput icon="user" :placeholder="t('用户名')" v-model="form.username" @enter="submit" />
        </Field>
        <Field :label="t('密码')" required>
          <TextInput icon="lock" type="password" :placeholder="t('密码')" v-model="form.pw" @enter="submit" />
        </Field>
        <Button variant="primary" size="lg" block :loading="busy" @click="submit">{{ t('登录') }}</Button>
      </div>
    </div>
  </AuthShell>
</template>
