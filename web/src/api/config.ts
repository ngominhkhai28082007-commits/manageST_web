/**
 * Địa chỉ máy chủ OGK-Server, đặt bằng biến môi trường VITE_API_URL lúc chạy hoặc build (xem `.env.api`).
 * Để trống: web chạy bằng "máy chủ giả" trong trình duyệt (bản bấm thử, không cần máy chủ).
 */
export const API_URL: string = String(import.meta.env.VITE_API_URL ?? '').replace(/\/+$/, '')

export const IS_REMOTE = API_URL !== ''

/**
 * Địa chỉ WebSocket cùng máy chủ: http -> ws, https -> wss. API_URL là đường dẫn cùng nguồn (vd "/api", qua proxy) thì ghép với
 * địa chỉ trang đang mở.
 */
export const WS_URL: string = API_URL.startsWith('/')
  ? `${typeof location !== 'undefined' && location.protocol === 'https:' ? 'wss' : 'ws'}://${typeof location !== 'undefined' ? location.host : ''}${API_URL}`
  : API_URL.replace(/^http/, 'ws')
