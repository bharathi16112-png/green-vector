import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'

// https://vite.dev/config/
export default defineConfig({
  plugins: [react()],
  optimizeDeps: {
    // Prevent Vite from bundling the MapLibre worker — it must stay as a
    // separate chunk so setWorkerUrl() can reference a real URL at runtime.
    exclude: ['maplibre-gl'],
  },
})
