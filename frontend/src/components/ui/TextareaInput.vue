<script setup lang="ts">
defineProps<{ modelValue?: string; invalid?: boolean; placeholder?: string; rows?: number }>()
const emit = defineEmits<{ (e: 'update:modelValue', v: string): void }>()
</script>

<template>
  <textarea
    class="textarea"
    :class="{ invalid }"
    :value="modelValue"
    :placeholder="placeholder"
    :rows="rows"
    @input="emit('update:modelValue', ($event.target as HTMLTextAreaElement).value)"
  />
</template>
