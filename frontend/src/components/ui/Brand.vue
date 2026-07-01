<script setup lang="ts">
import Icon from '@/components/Icon.vue'
import { useAppStore } from '@/stores/app'

const props = withDefaults(defineProps<{ size?: number; compact?: boolean; showSubtitle?: boolean }>(), {
  size: 38,
  showSubtitle: true,
})
const app = useAppStore()
</script>

<template>
  <div class="row gap-10">
    <div
      :style="{
        width: props.size + 'px',
        height: props.size + 'px',
        borderRadius: props.size * 0.3 + 'px',
        background: 'var(--accent)',
        display: 'grid',
        placeItems: 'center',
        color: 'var(--text-onAccent)',
        boxShadow: 'var(--shadow-md)',
        flex: 'none',
      }"
    >
      <Icon name="layers" :stroke-width="2" :style="{ width: props.size * 0.55 + 'px', height: props.size * 0.55 + 'px' }" />
    </div>
    <div v-if="!compact" class="stack">
      <div :style="{ fontSize: '18px', fontWeight: 720, letterSpacing: 0, lineHeight: 1.2 }">{{ app.siteName }}</div>
      <div
        v-if="showSubtitle && app.siteSubtitle"
        :style="{ fontSize: '12px', color: 'var(--text-tertiary)', lineHeight: 1.35, maxWidth: '220px' }"
      >
        {{ app.siteSubtitle }}
      </div>
    </div>
  </div>
</template>
