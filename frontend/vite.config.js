import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'

// The web page runs on http://localhost:5173 and the Python back end on port 8000.
// The "proxy" line below passes anything the page asks for under /api to the back
// end, so the page's code can simply fetch('/api/chat') without knowing the port.
export default defineConfig({
  plugins: [react()],
  server: {
    port: 5173,
    proxy: {
      // xfwd tells the back end which address each request came from, so that it can
      // refuse anything that did not come from this computer.
      '/api': { target: 'http://127.0.0.1:8000', xfwd: true },
    },
  },
})
