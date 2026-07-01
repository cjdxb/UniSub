<script setup lang="ts">
import { computed } from 'vue'
import Icon from '@/components/Icon.vue'

const props = withDefaults(
  defineProps<{ tone?: 'info' | 'warning' | 'accent' | 'danger'; icon?: string }>(),
  { tone: 'info' },
)
const defaultIcon: Record<string, string> = { info: 'info', warning: 'alert', accent: 'sparkle', danger: 'alertCircle' }
const iconName = computed(() => props.icon || defaultIcon[props.tone])
</script>

<template>
  <div class="banner" :class="'banner-' + tone">
    <Icon :name="iconName" />
    <div style="flex: 1"><slot /></div>
    <slot name="action" />
  </div>
</template>
