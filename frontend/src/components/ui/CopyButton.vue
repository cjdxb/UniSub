<script setup lang="ts">
import { ref } from 'vue'
import Button from './Button.vue'
import { t } from '@/i18n'
import { toast } from '@/composables/toast'

const props = withDefaults(
  defineProps<{
    text: string
    label?: string
    size?: 'sm' | 'lg'
    variant?: 'primary' | 'secondary' | 'ghost'
    block?: boolean
  }>(),
  { variant: 'secondary' },
)

const done = ref(false)
async function copy() {
  try {
    if (navigator.clipboard) await navigator.clipboard.writeText(props.text)
  } catch {
    /* ignore clipboard failures */
  }
  done.value = true
  toast(t('已复制到剪贴板'))
  setTimeout(() => (done.value = false), 1600)
}
</script>

<template>
  <Button :variant="variant" :size="size" :block="block" :icon="done ? 'check' : 'copy'" @click="copy">
    {{ done ? t('已复制') : (label || t('复制链接')) }}
  </Button>
</template>
