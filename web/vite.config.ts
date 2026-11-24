import tailwindcss from '@tailwindcss/vite'
import react from '@vitejs/plugin-react'
import { defineConfig } from 'vitest/config'

// https://vite.dev/config/
export default defineConfig({
  plugins: [react(), tailwindcss()],
  // Bản nối máy chủ (`npm run dev:api`) gọi "/api/..." cùng nguồn với trang, Vite chuyển tiếp sang OGK-Server. Cùng nguồn thì cookie phiên
  // SameSite=Lax của phụ huynh đi kèm được (đề F5.2); localhost:5173 và 127.0.0.1:8000 là hai "site" khác nhau nên gọi thẳng thì không.
  server: {
    proxy: {
      '/api': { target: process.env.OGK_API_TARGET ?? 'http://127.0.0.1:8000', changeOrigin: true, ws: true, rewrite: (path) => path.replace(/^\/api/, '') },
    },
  },
  // Kho dữ liệu là hàm thuần nên chạy test trong Node là đủ, không cần giả lập trình duyệt.
  test: { environment: 'node' },
})
