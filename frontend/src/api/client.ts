import axios, { type AxiosRequestConfig } from 'axios'

export interface ApiErrorPayload {
  code: string
  messageKey?: string
  messageParams?: Record<string, unknown>
  details?: Record<string, unknown>
}

/** Thrown for any non-success API response. Carries the backend error code. */
export class ApiError extends Error {
  code: string
  status: number
  messageParams?: Record<string, unknown>
  details?: Record<string, unknown>

  constructor(payload: ApiErrorPayload, status: number) {
    super(payload.code)
    this.code = payload.code
    this.status = status
    this.messageParams = payload.messageParams
    this.details = payload.details
  }
}

const http = axios.create({
  baseURL: '/',
  withCredentials: true,
  headers: { 'Content-Type': 'application/json' },
})

// Listeners notified on 401 (session expired) so the app can redirect to login.
const unauthorizedHandlers = new Set<() => void>()
export function onUnauthorized(fn: () => void) {
  unauthorizedHandlers.add(fn)
  return () => unauthorizedHandlers.delete(fn)
}

async function request<T>(config: AxiosRequestConfig): Promise<T> {
  try {
    const res = await http.request(config)
    const body = res.data
    if (body && typeof body === 'object' && 'success' in body) {
      if (body.success) return body.data as T
      throw new ApiError(body.error as ApiErrorPayload, res.status)
    }
    return body as T
  } catch (err) {
    if (err instanceof ApiError) {
      if (err.status === 401) unauthorizedHandlers.forEach((fn) => fn())
      throw err
    }
    if (axios.isAxiosError(err)) {
      const status = err.response?.status ?? 0
      const body = err.response?.data
      if (status === 401) unauthorizedHandlers.forEach((fn) => fn())
      if (body && typeof body === 'object' && 'error' in body) {
        throw new ApiError(body.error as ApiErrorPayload, status)
      }
      throw new ApiError({ code: status === 0 ? 'NETWORK_ERROR' : 'SERVER_ERROR' }, status)
    }
    throw new ApiError({ code: 'SERVER_ERROR' }, 0)
  }
}

export const api = {
  get: <T>(url: string, config?: AxiosRequestConfig) => request<T>({ ...config, method: 'get', url }),
  post: <T>(url: string, data?: unknown, config?: AxiosRequestConfig) =>
    request<T>({ ...config, method: 'post', url, data }),
  put: <T>(url: string, data?: unknown, config?: AxiosRequestConfig) =>
    request<T>({ ...config, method: 'put', url, data }),
  delete: <T>(url: string, config?: AxiosRequestConfig) => request<T>({ ...config, method: 'delete', url }),
}

export type Paginated<T> = { items: T[]; page: number; pageSize: number; total: number }
