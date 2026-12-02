import react from '@vitejs/plugin-react'
import tailwindcss from '@tailwindcss/vite'
import { defineConfig, type ProxyOptions } from 'vite'

// The replica frontend is the prebuilt bundle from
// https://coding-task-factory.vercel.app/ served verbatim from `public/`.
// Its API calls are rewritten to /replica-api so they do not collide with this
// repository's own Control Room API under /api.
const upstream = process.env.REPLICA_API_ORIGIN ?? 'http://127.0.0.1:8001'
const replicaProxy: Record<string, ProxyOptions> = {
  '/replica-api': {
    target: upstream,
    changeOrigin: true,
    rewrite: (path) => path.replace(/^\/replica-api/, '/api'),
  },
}

export default defineConfig({
  plugins: [react(), tailwindcss()],
  server: { proxy: replicaProxy },
  preview: { proxy: replicaProxy },
  build: {
    modulePreload: { polyfill: false },
  },
})
