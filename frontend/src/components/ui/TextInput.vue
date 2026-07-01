<script setup lang="ts">
import Icon from '@/components/Icon.vue'

withDefaults(
  defineProps<{
    modelValue?: string
    invalid?: boolean
    icon?: string
    type?: string
    placeholder?: string
    disabled?: boolean
    mono?: boolean
    autofocus?: boolean
  }>(),
  { type: 'text' },
)
const emit = defineEmits<{
  (e: 'update:modelValue', v: string): void
  (e: 'enter'): void
}>()

function onInput(ev: Event) {
  emit('update:modelValue', (ev.target as HTMLInputElement).value)
}
</script>

<template>
  <div v-if="icon" class="input-affix">
    <Icon :name="icon" />
    <input
      class="input"
      :class="{ invalid, mono }"
      :type="type"
      :value="modelValue"
      :placeholder="placeholder"
      :disabled="disabled"
      :autofocus="autofocus"
      @input="onInput"
      @keydown.enter="emit('enter')"
    />
  </div>
  <input
    v-else
    class="input"
    :class="{ invalid, mono }"
    :type="type"
    :value="modelValue"
    :placeholder="placeholder"
    :disabled="disabled"
    :autofocus="autofocus"
    @input="onInput"
    @keydown.enter="emit('enter')"
  />
</template>
