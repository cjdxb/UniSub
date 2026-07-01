<script setup lang="ts">
import { computed } from 'vue'
import Badge from './Badge.vue'
import { t } from '@/i18n'

const props = defineProps<{ status: string }>()

type Tone = 'neutral' | 'success' | 'danger' | 'warning'
const map: Record<string, [Tone, string, boolean]> = {
  ok: ['success', '正常', true],
  normal: ['success', '正常', true],
  active: ['success', '正常', true],
  error: ['danger', '错误', false],
  valid: ['success', '有效', true],
  soon: ['warning', '即将过期', false],
  expired: ['danger', '已过期', false],
  never: ['neutral', '从未拉取', false],
}
const resolved = computed(() => map[props.status] || (['neutral', props.status, false] as [Tone, string, boolean]))
</script>

<template>
  <Badge :tone="resolved[0]" :dot="resolved[2]">{{ t(resolved[1]) }}</Badge>
</template>
