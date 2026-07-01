<script setup lang="ts">
import { computed, useSlots } from 'vue'
import Icon from '@/components/Icon.vue'

const props = withDefaults(
  defineProps<{
    variant?: 'primary' | 'secondary' | 'ghost' | 'danger' | 'danger-soft'
    size?: 'sm' | 'lg'
    icon?: string
    iconRight?: string
    loading?: boolean
    block?: boolean
    disabled?: boolean
  }>(),
  { variant: 'secondary' },
)

const slots = useSlots()
const hasContent = computed(() => !!slots.default)

const cls = computed(() => {
  const c = ['btn', 'btn-' + props.variant]
  if (props.size) c.push('btn-' + props.size)
  if (props.block) c.push('btn-block')
  if (!hasContent.value) c.push('btn-icon')
  return c
})
</script>

<template>
  <button :class="cls" :disabled="disabled || loading">
    <span
      v-if="loading"
      class="spinner"
      :class="{ onAccent: variant === 'primary' }"
      :style="{ width: '15px', height: '15px', borderWidth: '2px' }"
    />
    <Icon v-else-if="icon" :name="icon" />
    <slot />
    <Icon v-if="iconRight" :name="iconRight" />
  </button>
</template>
