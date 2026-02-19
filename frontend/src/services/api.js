import axios from 'axios'

const BASE_URL = import.meta.env.VITE_API_URL || 'http://localhost:8000'

const api = axios.create({
  baseURL: `${BASE_URL}/api/v1`,
  headers: { 'Content-Type': 'application/json' },
})

api.interceptors.response.use(
  (res) => res,
  (err) => {
    const msg =
      err.response?.data?.detail ||
      err.response?.data?.message ||
      err.message ||
      'An unexpected error occurred'
    return Promise.reject(new Error(typeof msg === 'string' ? msg : JSON.stringify(msg)))
  }
)

// ── Vendors ──────────────────────────────────────────────────────────────────
export const vendorApi = {
  list: (activeOnly = false) =>
    api.get('/vendors', { params: { active_only: activeOnly } }).then((r) => r.data),
  get: (id) => api.get(`/vendors/${id}`).then((r) => r.data),
  create: (data) => api.post('/vendors', data).then((r) => r.data),
  update: (id, data) => api.put(`/vendors/${id}`, data).then((r) => r.data),
  delete: (id) => api.delete(`/vendors/${id}`),
  updatePriority: (id, priority) =>
    api.patch(`/vendors/${id}/priority`, null, { params: { priority } }).then((r) => r.data),
}

// ── Countries ─────────────────────────────────────────────────────────────────
export const countryApi = {
  list: () => api.get('/countries').then((r) => r.data),
  listAliases: () => api.get('/countries/aliases').then((r) => r.data),
  suggestions: (q) => api.get('/countries/suggestions', { params: { q } }).then((r) => r.data),
  create: (data) => api.post('/countries', data).then((r) => r.data),
  resolveMapping: (data) => api.post('/countries/resolve-mapping', data).then((r) => r.data),
}

// ── Use Cases ──────────────────────────────────────────────────────────────────
export const useCaseApi = {
  list: () => api.get('/use-cases').then((r) => r.data),
  create: (data) => api.post('/use-cases', data).then((r) => r.data),
  delete: (id) => api.delete(`/use-cases/${id}`),
}

// ── Quotes ────────────────────────────────────────────────────────────────────
export const quoteApi = {
  list: (params = {}) => api.get('/quotes', { params }).then((r) => r.data),

  upload: (file) => {
    const form = new FormData()
    form.append('file', file)
    return api
      .post('/quotes/upload', form, { headers: { 'Content-Type': 'multipart/form-data' } })
      .then((r) => r.data)
  },

  getSessionStatus: (sessionId) =>
    api.get(`/quotes/upload/${sessionId}/status`).then((r) => r.data),

  resolveCountries: (sessionId, data) =>
    api.post(`/quotes/upload/${sessionId}/resolve-countries`, data).then((r) => r.data),

  confirmUpload: (sessionId, data) =>
    api.post(`/quotes/upload/${sessionId}/confirm`, data).then((r) => r.data),
}

// ── Analysis ──────────────────────────────────────────────────────────────────
export const analysisApi = {
  run: (data) => api.post('/analysis/run', data).then((r) => r.data),
}

// ── Dashboard ─────────────────────────────────────────────────────────────────
export const dashboardApi = {
  stats: () => api.get('/dashboard/stats').then((r) => r.data),
}

export default api
