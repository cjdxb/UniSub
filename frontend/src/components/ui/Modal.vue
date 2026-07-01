<script setup lang="ts">
import { onMounted, onUnmounted } from 'vue'
import Icon from '@/components/Icon.vue'

const props = defineProps<{
  title?: string
  subtitle?: string
  size?: 'wide' | 'xwide'
  footerBetween?: boolean
}>()
const emit = defineEmits<{ (e: 'close'): void }>()

function onKey(e: KeyboardEvent) {
  if (e.key === 'Escape') emit('close')
}
onMounted(() => window.addEventListener('keydown', onKey))
onUnmounted(() => window.removeEventListener('keydown', onKey))

function onOverlay(e: MouseEvent) {
  if (e.target === e.currentTarget) emit('close')
}
</script>

<template>
  <div class="overlay center" @mousedown="onOverlay">
    <div class="modal" :class="props.size ? props.size : ''">
      <div class="modal-head">
        <div>
          <h2>{{ title }}</h2>
          <div v-if="subtitle" class="sub">{{ subtitle }}</div>
        </div>
        <button class="close-x" @click="emit('close')"><Icon name="x" /></button>
      </div>
      <div class="modal-body"><slot /></div>
      <div v-if="$slots.footer" class="modal-foot" :class="{ between: footerBetween }">
        <slot name="footer" />
      </div>
    </div>
  </div>
</template>
