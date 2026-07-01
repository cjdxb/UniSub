<script setup lang="ts">
import { computed } from 'vue'
import Badge from '@/components/ui/Badge.vue'
import { t } from '@/i18n'
import { tokenStatusOf } from '@/utils/format'
import type { TokenStatus } from '@/api'

const props = defineProps<{ expiresAt: string | null; status?: TokenStatus }>()
const resolved = computed(() => tokenStatusOf(props.expiresAt, props.status))
const map: Record<TokenStatus, [string, string]> = {
  active: ['success', '有效'],
  soon: ['warning', '即将过期'],
  expired: ['danger', '已过期'],
}
</script>

<template>
  <Badge :tone="(map[resolved][0] as any)" dot>{{ t(map[resolved][1]) }}</Badge>
</template>
