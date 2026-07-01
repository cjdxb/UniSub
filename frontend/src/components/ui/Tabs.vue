<script setup lang="ts">
import Icon from '@/components/Icon.vue'

defineProps<{ tabs: { id: string; label: string; icon?: string }[]; modelValue: string }>()
const emit = defineEmits<{ (e: 'update:modelValue', v: string): void }>()
</script>

<template>
  <div class="tabs">
    <button
      v-for="tab in tabs"
      :key="tab.id"
      :class="{ active: modelValue === tab.id }"
      @click="emit('update:modelValue', tab.id)"
    >
      <Icon v-if="tab.icon" :name="tab.icon" />
      <span>{{ tab.label }}</span>
    </button>
  </div>
</template>
