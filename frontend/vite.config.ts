/// <reference types="vitest" />
import react from '@vitejs/plugin-react'
import tailwindcss from '@tailwindcss/vite'
import { defineConfig } from 'vitest/config'

// https://vite.dev/config/
// EXT-11: Domain-aware proxy configuration
const apiProxy = {
  '/api': {
    target:
      process.env.VITE_PUBLIC_BASE_URL || process.env.VITE_PROXY_TARGET || 'http://127.0.0.1:8000',
    changeOrigin: true,
    secure: process.env.VITE_HTTPS === 'true',
  },
}
export const PUBLIC_BASE_URL = process.env.VITE_PUBLIC_BASE_URL || undefined

export default defineConfig({
  plugins: [react(), tailwindcss()],
  server: {
    proxy: apiProxy,
  },
  preview: {
    proxy: apiProxy,
  },
  test: {
    environment: 'jsdom',
    globals: true,
    setupFiles: './src/test/setup.ts',
    exclude: ['**/node_modules/**', '**/e2e/**'],
  },
})
