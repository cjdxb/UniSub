<script setup lang="ts">
import Icon from '@/components/Icon.vue'

defineProps<{ modelValue?: string; disabled?: boolean }>()
const emit = defineEmits<{ (e: 'update:modelValue', v: string): void }>()
</script>

<template>
  <div class="select-wrap">
    <select
      class="select"
      :value="modelValue"
      :disabled="disabled"
      @change="emit('update:modelValue', ($event.target as HTMLSelectElement).value)"
    >
      <slot />
    </select>
    <Icon name="chevDown" class="chev" />
  </div>
</template>
