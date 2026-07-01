<script setup lang="ts">
import { ref } from 'vue'
import Icon from '@/components/Icon.vue'

const props = withDefaults(
  defineProps<{ modelValue: string[]; placeholder?: string; max?: number }>(),
  { max: 50 },
)
const emit = defineEmits<{ (e: 'update:modelValue', v: string[]): void }>()

const draft = ref('')

function add(raw: string) {
  const parts = raw
    .split(/[,，\n]/)
    .map((s) => s.trim())
    .filter(Boolean)
  const next = [...props.modelValue]
  parts.forEach((p) => {
    if (p.length <= 32 && !next.includes(p) && next.length < props.max) next.push(p)
  })
  emit('update:modelValue', next)
  draft.value = ''
}
function removeAt(i: number) {
  emit('update:modelValue', props.modelValue.filter((_, j) => j !== i))
}
function onKeydown(e: KeyboardEvent) {
  if (e.key === 'Enter' || e.key === ',') {
    e.preventDefault()
    if (draft.value.trim()) add(draft.value)
  }
}
function onBlur() {
  if (draft.value.trim()) add(draft.value)
}
</script>

<template>
  <div>
    <div class="row wrap gap-6" :style="{ marginBottom: modelValue.length ? '9px' : '0' }">
      <span v-for="(tag, i) in modelValue" :key="i" class="tagchip">
        <span>{{ tag }}</span>
        <button @click="removeAt(i)"><Icon name="x" /></button>
      </span>
    </div>
    <input
      class="input"
      :placeholder="placeholder"
      v-model="draft"
      @keydown="onKeydown"
      @blur="onBlur"
    />
  </div>
</template>
