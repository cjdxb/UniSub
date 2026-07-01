<script setup lang="ts">
import { ref } from 'vue'
import Modal from './Modal.vue'
import Button from './Button.vue'
import { t } from '@/i18n'

const props = withDefaults(
  defineProps<{
    title: string
    message?: string
    confirmText?: string
    danger?: boolean
  }>(),
  { confirmText: '' },
)
const emit = defineEmits<{ (e: 'confirm'): void; (e: 'close'): void }>()

const busy = ref(false)
function onConfirm() {
  busy.value = true
  emit('confirm')
}
</script>

<template>
  <Modal :title="title" @close="emit('close')">
    <div :style="{ fontSize: '13.5px', color: 'var(--text-secondary)', lineHeight: 1.6 }">{{ message }}</div>
    <slot />
    <template #footer>
      <Button variant="ghost" @click="emit('close')">{{ t('取消') }}</Button>
      <Button :variant="danger ? 'danger' : 'primary'" :loading="busy" @click="onConfirm">
        {{ confirmText || t('确认') }}
      </Button>
    </template>
  </Modal>
</template>
