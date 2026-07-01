<script setup lang="ts">
import Brand from '@/components/ui/Brand.vue'
import LangToggle from '@/components/ui/LangToggle.vue'
</script>

<template>
  <div
    :style="{
      minHeight: '100dvh',
      display: 'grid',
      placeItems: 'center',
      padding: '24px',
      position: 'relative',
      background: 'radial-gradient(120% 80% at 50% -10%, var(--bg-grad-1), var(--bg-grad-2))',
    }"
  >
    <div :style="{ position: 'absolute', top: '20px', right: '22px' }"><LangToggle /></div>
    <div :style="{ width: '100%', maxWidth: '400px', animation: 'fadeUp .4s ease' }">
      <div class="row" :style="{ justifyContent: 'center', marginBottom: '26px' }"><Brand /></div>
      <slot />
      <slot name="foot" />
    </div>
  </div>
</template>
