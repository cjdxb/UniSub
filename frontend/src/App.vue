<script setup lang="ts">
import { onMounted, watchEffect } from 'vue'
import { useRouter } from 'vue-router'
import { onUnauthorized } from '@/api'
import { useAuthStore } from '@/stores/auth'
import { useAppStore } from '@/stores/app'
import ToastHost from '@/components/ui/ToastHost.vue'

const router = useRouter()
const auth = useAuthStore()
const app = useAppStore()

watchEffect(() => {
  document.title = app.siteName || 'UniSub'
})

onMounted(() => {
  // On any 401, clear the session and bounce to login.
  onUnauthorized(() => {
    if (auth.user) auth.user = null
    if (router.currentRoute.value.name !== 'login') {
      router.replace({ name: 'login' })
    }
  })
})
</script>

<template>
  <router-view />
  <ToastHost />
</template>
