<script setup lang="ts">
import Icon from '@/components/Icon.vue'

withDefaults(defineProps<{ icon?: string; title?: string; desc?: string }>(), { icon: 'inbox' })
</script>

<template>
  <div class="empty">
    <div class="ico"><Icon :name="icon" /></div>
    <h3 v-if="title">{{ title }}</h3>
    <p v-if="desc">{{ desc }}</p>
    <div v-if="$slots.action" class="actions"><slot name="action" /></div>
  </div>
</template>
