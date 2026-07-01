<script setup lang="ts">
import { locale, setLocale, type Locale } from '@/i18n'

const opts: [Locale, string][] = [
  ['zh-CN', '中'],
  ['en', 'EN'],
]
</script>

<template>
  <div class="segmented" title="切换语言 / Switch language">
    <button
      v-for="[code, label] in opts"
      :key="code"
      :class="{ active: locale === code }"
      :style="{ fontWeight: 600, minWidth: '30px' }"
      @click="setLocale(code)"
    >
      {{ label }}
    </button>
  </div>
</template>
