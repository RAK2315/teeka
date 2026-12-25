import { copyFileSync, mkdirSync } from 'node:fs'
import tailwindcss from '@tailwindcss/vite'
import react from '@vitejs/plugin-react'
import { defineConfig } from 'vite'

let out = 'dist'

export default defineConfig({
  plugins: [
    react(),
    tailwindcss(),
    {
      // So /demo works on a plain static host with no rewrite rules.
      name: 'demo-page',
      apply: 'build',
      configResolved(config) { out = config.build.outDir },
      closeBundle() {
        mkdirSync(`${out}/demo`, { recursive: true })
        copyFileSync(`${out}/index.html`, `${out}/demo/index.html`)
      },
    },
  ],
  server: { proxy: { '/api': 'http://127.0.0.1:7860' } },
})
