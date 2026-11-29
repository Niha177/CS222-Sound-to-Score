import react from '@vitejs/plugin-react'
import { defineConfig } from 'vite'

// Flask backend (backend/app.py). Uses 127.0.0.1 rather than localhost
// because Flask only listens on IPv4 and localhost can resolve to IPv6.
const BACKEND_URL = 'http://127.0.0.1:5001'

// https://vite.dev/config/
export default defineConfig({
  plugins: [react()],
  server: {
    // Forward backend requests through the Vite dev server so the browser
    // sees them as same-origin and CORS never applies.
    proxy: {
      '/api': BACKEND_URL,
      '/convert': BACKEND_URL,
    },
  },
})
