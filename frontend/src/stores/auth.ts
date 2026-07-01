import { defineStore } from 'pinia'
import { ref, computed } from 'vue'
import { authApi, ApiError, type User } from '@/api'

function isUser(value: unknown): value is User {
  if (!value || typeof value !== 'object') return false
  const candidate = value as Partial<User>
  return (
    typeof candidate.id === 'string' &&
    typeof candidate.username === 'string' &&
    (candidate.role === 'admin' || candidate.role === 'user')
  )
}

export const useAuthStore = defineStore('auth', () => {
  const user = ref<User | null>(null)
  const loaded = ref(false)

  const isAuthenticated = computed(() => user.value != null)
  const isAdmin = computed(() => user.value?.role === 'admin')

  /** Fetch the current user; swallow 401 (means "not logged in"). */
  async function fetchMe() {
    try {
      const currentUser = await authApi.me()
      if (!isUser(currentUser)) throw new ApiError({ code: 'INVALID_CREDENTIALS' }, 401)
      user.value = currentUser
    } catch (e) {
      if (e instanceof ApiError && e.status === 401) user.value = null
      else throw e
    } finally {
      loaded.value = true
    }
  }

  async function login(username: string, password: string) {
    const loggedInUser = await authApi.login(username, password)
    if (!isUser(loggedInUser)) throw new ApiError({ code: 'INVALID_CREDENTIALS' }, 401)
    user.value = loggedInUser
    loaded.value = true
    return loggedInUser
  }

  async function logout() {
    try {
      await authApi.logout()
    } catch {
      // Logout must still clear local state if the server session already expired.
    } finally {
      user.value = null
      loaded.value = true
    }
  }

  return { user, loaded, isAuthenticated, isAdmin, fetchMe, login, logout }
})
