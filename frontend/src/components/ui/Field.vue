<script setup lang="ts">
import Icon from '@/components/Icon.vue'

defineProps<{
  label?: string
  required?: boolean
  hint?: string
  error?: string
}>()
</script>

<template>
  <div class="field">
    <label v-if="label" class="label">
      <span>{{ label }}</span>
      <span v-if="required" class="req">*</span>
      <slot name="label-extra" />
    </label>
    <slot />
    <div v-if="error" class="err-text">
      <Icon name="alertCircle" :style="{ width: '13px', height: '13px' }" />
      <span>{{ error }}</span>
    </div>
    <div v-else-if="hint" class="hint">{{ hint }}</div>
  </div>
</template>
