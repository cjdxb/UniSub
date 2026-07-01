<script setup lang="ts">
import { computed } from 'vue'
import { highlightYaml } from '@/utils/yaml'

const props = defineProps<{ code: string }>()
const html = computed(() => highlightYaml(props.code || ''))
</script>

<template>
  <pre class="code yaml-pre" v-html="html" />
</template>
