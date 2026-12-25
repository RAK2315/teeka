import { copyFileSync, mkdirSync } from 'node:fs'
import tailwindcss from '@tailwindcss/vite'
import react from '@vitejs/plugin-react'
import { defineConfig } from 'vite'

export default defineConfig({
  plugins: [
    react(),
    tailwindcss(),
    {
      // So /demo works on a plain static host with no rewrite rules.
      name: 'demo-page',
      apply: 'build',
      closeBundle() {
        mkdirSync('dist/demo', { recursive: true })
        copyFileSync('dist/index.html', 'dist/demo/index.html')
      },
    },
  ],
  server: { proxy: { '/api': 'http://127.0.0.1:7860' } },
})
