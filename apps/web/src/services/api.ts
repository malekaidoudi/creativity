import axios from 'axios'

let accessToken: string | null = null
let onUnauthenticatedCallback: (() => void) | null = null

export const setAccessToken = (token: string | null) => {
  accessToken = token
}

export const registerOnUnauthenticated = (callback: () => void) => {
  onUnauthenticatedCallback = callback
}

export const api = axios.create({
  baseURL: import.meta.env.VITE_API_URL || 'http://localhost:3000/v1',
  withCredentials: true, // Required to send cookies (refresh token)
})

// Request Interceptor: Attach the stored Access Token to the Authorization header
api.interceptors.request.use(
  (config) => {
    if (accessToken) {
      config.headers.Authorization = `Bearer ${accessToken}`
    }
    return config
  },
  (error) => Promise.reject(error),
)

// Response Interceptor: Handle 401s by renewing access tokens automatically
let isRefreshing = false
let failedQueue: Array<{
  resolve: (token: string | null) => void
  reject: (error: unknown) => void
}> = []

const processQueue = (error: unknown, token: string | null = null) => {
  failedQueue.forEach((prom) => {
    if (error) {
      prom.reject(error)
    } else {
      prom.resolve(token)
    }
  })
  failedQueue = []
}

api.interceptors.response.use(
  (response) => response,
  async (error) => {
    const originalRequest = error.config

    // Never retry auth paths to prevent infinite refresh loops
    if (originalRequest.url?.includes('/auth/')) {
      return Promise.reject(error)
    }

    if (error.response?.status === 401 && !originalRequest._retry) {
      if (isRefreshing) {
        return new Promise<string | null>((resolve, reject) => {
          failedQueue.push({ resolve, reject })
        })
          .then((token) => {
            originalRequest.headers.Authorization = `Bearer ${token}`
            return api(originalRequest)
          })
          .catch((err) => Promise.reject(err))
      }

      originalRequest._retry = true
      isRefreshing = true

      try {
        const res = await api.post('/auth/refresh')
        const token = res.data?.data?.accessToken

        if (!token) {
          throw new Error('Token verification failed')
        }

        setAccessToken(token)
        originalRequest.headers.Authorization = `Bearer ${token}`
        processQueue(null, token)

        return api(originalRequest)
      } catch (refreshError) {
        processQueue(refreshError, null)
        setAccessToken(null)
        if (onUnauthenticatedCallback) {
          onUnauthenticatedCallback()
        }
        return Promise.reject(refreshError)
      } finally {
        isRefreshing = false
      }
    }

    // Central retry handler for idempotent GET requests
    const maxRetries = 3
    const baseDelay = 1000
    const isGetRequest = originalRequest?.method?.toLowerCase() === 'get'
    const isNetworkOrServerError = !error.response || error.response.status >= 500

    if (originalRequest && isGetRequest && isNetworkOrServerError) {
      originalRequest._retryCount = originalRequest._retryCount || 0
      if (originalRequest._retryCount < maxRetries) {
        originalRequest._retryCount += 1
        const delay = baseDelay * Math.pow(2, originalRequest._retryCount - 1)
        await new Promise((resolve) => setTimeout(resolve, delay))
        return api(originalRequest)
      }
    }

    return Promise.reject(error)
  },
)

export default api
