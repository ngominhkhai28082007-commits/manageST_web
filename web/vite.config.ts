import tailwindcss from '@tailwindcss/vite'
import react from '@vitejs/plugin-react'
import { loadEnv } from 'vite'
import type { Plugin } from 'vite'
import { defineConfig } from 'vitest/config'
import { buildCsp, securityHeaders } from './csp.ts'

/** Bản build có CSP trong thẻ <meta> đặt đầu <head>, để dù chạy sau máy chủ tĩnh nào cũng có chính sách nội dung. Chế độ dev không có (cần mã inline của HMR). */
function csp(apiUrl: string): Plugin {
  return {
    name: 'ogk-csp',
    apply: 'build',
    transformIndexHtml: () => [{ tag: 'meta', attrs: { 'http-equiv': 'Content-Security-Policy', content: buildCsp(apiUrl, { header: false }) }, injectTo: 'head-prepend' }],
  }
}

// https://vite.dev/config/
export default defineConfig(({ mode }) => {
  // Bản nối máy chủ (`npm run dev:api`) gọi "/api/..." cùng nguồn với trang, Vite chuyển tiếp sang OGK-Server. Cùng nguồn thì cookie phiên
  // SameSite=Lax của phụ huynh đi kèm được (đề F5.2); localhost:5173 và 127.0.0.1:8000 là hai "site" khác nhau nên gọi thẳng thì không.
  const proxy = {
    '/api': { target: process.env.OGK_API_TARGET ?? 'http://127.0.0.1:8000', changeOrigin: true, ws: true, rewrite: (path: string) => path.replace(/^\/api/, '') },
  }
  const apiUrl = loadEnv(mode, process.cwd(), 'VITE_').VITE_API_URL ?? ''
  return {
    plugins: [react(), tailwindcss(), csp(apiUrl)],
    server: { proxy },
    // `npm run preview` (và nhiều máy chủ tĩnh) gửi được tiêu đề HTTP: lúc đó có đủ cả chỉ thị mà <meta> không hiểu (chống nhúng).
    preview: { headers: securityHeaders(apiUrl), proxy },
    // Kho dữ liệu là hàm thuần nên chạy test trong Node là đủ, không cần giả lập trình duyệt.
    test: { environment: 'node' },
  }
})
