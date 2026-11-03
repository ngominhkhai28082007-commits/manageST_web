import tailwindcss from '@tailwindcss/vite'
import react from '@vitejs/plugin-react'
import { defineConfig } from 'vitest/config'

// https://vite.dev/config/
export default defineConfig({
  plugins: [react(), tailwindcss()],
  // Kho dữ liệu là hàm thuần nên chạy test trong Node là đủ, không cần giả lập trình duyệt.
  test: { environment: 'node' },
})
