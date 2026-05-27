import axios from 'axios'

const api = axios.create({ baseURL: '/api/v1' })

// Attach debug email header in non-prod (replaced by IAP in prod)
const debugEmail = import.meta.env.VITE_DEBUG_EMAIL
if (debugEmail) {
  api.defaults.headers.common['X-Debug-Email'] = debugEmail
}

export default api
