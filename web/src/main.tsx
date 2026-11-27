import { StrictMode } from 'react'
import { createRoot } from 'react-dom/client'
// Font đóng gói cùng ứng dụng: không gọi Google Fonts (trang của trẻ và phụ huynh không gửi địa chỉ IP cho bên thứ ba), và CSP không cần mở nguồn ngoài.
import '@fontsource/be-vietnam-pro/400.css'
import '@fontsource/be-vietnam-pro/500.css'
import '@fontsource/be-vietnam-pro/600.css'
import '@fontsource/be-vietnam-pro/700.css'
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
