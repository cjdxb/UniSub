<script setup lang="ts">
import Modal from '@/components/ui/Modal.vue'
import Button from '@/components/ui/Button.vue'
import Banner from '@/components/ui/Banner.vue'
import { t } from '@/i18n'

const emit = defineEmits<{ (e: 'close'): void }>()

const rows: { code: string; tone: string; title: string; desc: string }[] = [
  { code: '200', tone: 'success', title: t('Token 有效'), desc: t('返回 YAML 配置（缓存未过期直接返回，过期则重新拉取转换）。') },
  { code: '200', tone: 'warning', title: t('刷新失败 + 允许回退'), desc: t('返回上一次成功的 YAML，响应头标注 X-Cache: stale。') },
  { code: '403', tone: 'danger', title: t('Token 无效 / 已过期'), desc: t('Body 为空，不泄露订阅是否存在或用户信息。') },
  { code: '502', tone: 'danger', title: t('刷新失败 + 不允许回退'), desc: t('返回错误，不包含任何订阅内容。') },
]
</script>

<template>
  <Modal
    :title="t('客户端接入说明')"
    :subtitle="t('GET /sub/{token} · 无需登录，仅校验 token')"
    size="wide"
    @close="emit('close')"
  >
    <div class="stack gap-14">
      <Banner tone="accent">
        {{ t('将输出订阅链接填入 OpenClash / Clash Meta / Mihomo / Sing-box，即可自动获取并定时刷新配置。') }}
      </Banner>
      <div class="stack gap-10">
        <div
          v-for="(r, i) in rows"
          :key="i"
          class="row gap-12"
          :style="{ padding: '11px 14px', border: '1px solid var(--border)', borderRadius: 'var(--r-md)', alignItems: 'flex-start' }"
        >
          <span class="mono badge" :class="'badge-' + r.tone" :style="{ minWidth: '44px', justifyContent: 'center' }">{{ r.code }}</span>
          <div class="stack gap-3">
            <span :style="{ fontSize: '13.5px', fontWeight: 600 }">{{ r.title }}</span>
            <span class="faint" :style="{ fontSize: '12.5px' }">{{ r.desc }}</span>
          </div>
        </div>
      </div>
    </div>
    <template #footer>
      <Button variant="primary" @click="emit('close')">{{ t('知道了') }}</Button>
    </template>
  </Modal>
</template>
