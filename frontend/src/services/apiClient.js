/**
 * HTTP client for communicating with the RetailAI FastAPI backend via Vite's /api proxy.
 */

const API_BASE = '/api'
const TOKEN_KEY = 'retailai_auth_token'

export function getStoredToken() {
  return window.localStorage.getItem(TOKEN_KEY)
}

export function setStoredToken(token) {
  if (token) {
    window.localStorage.setItem(TOKEN_KEY, token)
  } else {
    window.localStorage.removeItem(TOKEN_KEY)
  }
}

async function request(path, options = {}) {
  const token = getStoredToken()
  const response = await fetch(`${API_BASE}${path}`, {
    headers: {
      'Content-Type': 'application/json',
      ...(token ? { Authorization: `Bearer ${token}` } : {}),
      ...(options.headers ?? {}),
    },
    ...options,
  })

  if (!response.ok) {
    let detail = `Request failed (${response.status})`
    try {
      const errBody = await response.json()
      if (errBody?.detail) detail = String(errBody.detail)
    } catch {
      // keep status message
    }
    throw new Error(detail)
  }

  if (response.status === 204) return null
  return response.json()
}

export const apiClient = {
  login: async (email, password) => {
    const data = await request('/auth/login', {
      method: 'POST',
      body: JSON.stringify({ email, password }),
    })
    setStoredToken(data.access_token)
    return data
  },
  getCurrentUser: () => request('/auth/me'),
  logout: async () => {
    try {
      await request('/auth/logout', { method: 'POST' })
    } finally {
      setStoredToken(null)
    }
  },
  getHealth: () => request('/health'),
  getDashboard: () => request('/dashboard'),
  getPromotions: () => request('/promotions'),
  createPromotion: (payload) =>
    request('/promotions', {
      method: 'POST',
      body: JSON.stringify(payload),
    }),
  updatePromotionStatus: (id, status) =>
    request(`/promotions/${encodeURIComponent(id)}`, {
      method: 'PATCH',
      body: JSON.stringify({ status }),
    }),
  deletePromotion: (id) =>
    request(`/promotions/${encodeURIComponent(id)}`, {
      method: 'DELETE',
    }),
  getSectionData: (sectionId) =>
    request(`/sections/${encodeURIComponent(sectionId)}`),
  simulatePromotion: (category, discountPct) =>
    request('/optimizer/simulate', {
      method: 'POST',
      body: JSON.stringify({ category, discount_pct: discountPct }),
    }),
  getSegmentationSummary: () => request('/segmentation/summary'),
  predictCustomerSegment: (payload) =>
    request('/segmentation/predict', {
      method: 'POST',
      body: JSON.stringify(payload),
    }),
  getForecastSummary: () => request('/forecast/summary'),
  predictDemand: (payload) =>
    request('/forecast/predict', {
      method: 'POST',
      body: JSON.stringify(payload),
    }),
  getRecommendationSummary: () => request('/recommendations/summary'),
  predictRecommendations: (payload) =>
    request('/recommendations/predict', {
      method: 'POST',
      body: JSON.stringify(payload),
    }),
  getOptimizerSummary: () => request('/optimizer/summary'),
  runOptimization: (payload) =>
    request('/optimizer/optimize', {
      method: 'POST',
      body: JSON.stringify(payload),
    }),
  getInventorySummary: () => request('/inventory/summary'),
  predictInventory: (payload) =>
    request('/inventory/predict', {
      method: 'POST',
      body: JSON.stringify(payload),
    }),
}
