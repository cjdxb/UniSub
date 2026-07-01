<script setup lang="ts">
import Icon from '@/components/Icon.vue'

withDefaults(
  defineProps<{
    tone?: 'neutral' | 'success' | 'danger' | 'warning' | 'info' | 'accent-line'
    dot?: boolean
    icon?: string
  }>(),
  { tone: 'neutral' },
)
</script>

<template>
  <span class="badge" :class="'badge-' + tone">
    <span v-if="dot" class="dot" />
    <Icon v-if="icon" :name="icon" />
    <slot />
  </span>
</template>
