<script setup lang="ts">
import { computed, ref } from 'vue'

const props = withDefaults(defineProps<{ modelValue: string; minRows?: number }>(), { minRows: 16 })
const emit = defineEmits<{ (e: 'update:modelValue', v: string): void }>()

const gutter = ref<HTMLDivElement | null>(null)
const lineCount = computed(() => Math.max(props.modelValue.split('\n').length, props.minRows))
const gutterLines = computed(() => Array.from({ length: lineCount.value }, (_, i) => i + 1))

function onScroll(e: Event) {
  if (gutter.value) gutter.value.scrollTop = (e.target as HTMLTextAreaElement).scrollTop
}
function onKeydown(e: KeyboardEvent) {
  if (e.key === 'Tab') {
    e.preventDefault()
    const ta = e.target as HTMLTextAreaElement
    const s = ta.selectionStart
    const v = ta.value
    emit('update:modelValue', v.slice(0, s) + '  ' + v.slice(ta.selectionEnd))
    requestAnimationFrame(() => {
      ta.selectionStart = ta.selectionEnd = s + 2
    })
  }
}
</script>

<template>
  <div class="code-editor">
    <div class="code-gutter" ref="gutter">
      <div v-for="n in gutterLines" :key="n">{{ n }}</div>
    </div>
    <textarea
      class="code-ta"
      spellcheck="false"
      :style="{ minHeight: minRows * 21 + 24 + 'px' }"
      :value="modelValue"
      @input="emit('update:modelValue', ($event.target as HTMLTextAreaElement).value)"
      @scroll="onScroll"
      @keydown="onKeydown"
    />
  </div>
</template>
