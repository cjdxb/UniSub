<script setup lang="ts">
import Icon from '@/components/Icon.vue'
import { toasts, dismissToast } from '@/composables/toast'

const iconFor: Record<string, string> = { success: 'checkCircle', error: 'alertCircle', info: 'info' }
</script>

<template>
  <div class="toast-wrap">
    <div v-for="item in toasts" :key="item.id" class="toast" :class="item.type">
      <Icon :name="iconFor[item.type] || 'info'" />
      <span>{{ item.message }}</span>
      <button class="x" @click="dismissToast(item.id)">
        <Icon name="x" :style="{ width: '14px', height: '14px' }" />
      </button>
    </div>
  </div>
</template>
