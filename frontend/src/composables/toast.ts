import { ref } from 'vue'

export type ToastType = 'success' | 'error' | 'info'
export interface ToastItem {
  id: number
  message: string
  type: ToastType
}

let nextId = 0
// Shared, app-wide toast queue rendered by <ToastHost />.
export const toasts = ref<ToastItem[]>([])

export function toast(message: string, type: ToastType = 'success') {
  const id = ++nextId
  toasts.value.push({ id, message, type })
  const ttl = type === 'error' ? 4200 : 2400
  setTimeout(() => dismissToast(id), ttl)
  return id
}

export function dismissToast(id: number) {
  toasts.value = toasts.value.filter((x) => x.id !== id)
}
