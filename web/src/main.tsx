import { StrictMode } from 'react'
import { createRoot } from 'react-dom/client'
import './index.css'
import App from './App.tsx'
import { IS_REMOTE } from './api/config.ts'
import { StoreProvider } from './data/store.tsx'

createRoot(document.getElementById('root')!).render(
  <StrictMode>
    {/* Bản có máy chủ thật: mỗi bên (phụ huynh / máy trẻ) có kho riêng, đặt trong areas.tsx. */}
    {IS_REMOTE ? (
      <App />
    ) : (
      <StoreProvider>
        <App />
      </StoreProvider>
    )}
  </StrictMode>,
)
