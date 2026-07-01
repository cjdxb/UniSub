<script setup lang="ts">
defineProps<{ k: string }>()
</script>

<template>
  <div class="kv">
    <div class="k">{{ k }}</div>
    <div class="v"><slot /></div>
  </div>
</template>
