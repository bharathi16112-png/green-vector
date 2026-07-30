import { StrictMode } from 'react'
import { createRoot } from 'react-dom/client'
import { setWorkerUrl } from 'maplibre-gl'
import './index.css'
import App from './App.tsx'

// ---------------------------------------------------------------------------
// MapLibre GL v6 + Vite: the worker URL must be set explicitly.
// Without this, Vite's bundler cannot resolve import.meta.url for the worker
// file and all GeoJSON/vector layers silently fail to render.
// ---------------------------------------------------------------------------
setWorkerUrl(new URL('maplibre-gl/dist/maplibre-gl-worker.mjs', import.meta.url).href)

createRoot(document.getElementById('root')!).render(
  <StrictMode>
    <App />
  </StrictMode>,
)
