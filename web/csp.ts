/**
 * Chính sách nội dung (CSP) của trang web phụ huynh và trang máy trẻ (ASVS V14.4). Chỉ tải mã, font, ảnh từ chính trang (font đã được đóng gói
 * cùng ứng dụng, không gọi Google Fonts); chỉ nói chuyện với chính trang và với máy chủ OGK nếu máy chủ ở địa chỉ khác; không cho nhúng,
 * không plugin. `style-src 'unsafe-inline'` vì React gắn style trực tiếp lên phần tử (thuộc tính `style`), còn mã thì không có chỗ nào chạy inline.
 */
export function buildCsp(apiUrl: string, { header = true } = {}): string {
  const connect = ["'self'"]
  if (/^https?:\/\//.test(apiUrl)) {
    const api = new URL(apiUrl)
    connect.push(api.origin, `${api.protocol === 'https:' ? 'wss' : 'ws'}://${api.host}`)
  }
  return [
    "default-src 'self'",
    "script-src 'self'",
    "style-src 'self' 'unsafe-inline'",
    "img-src 'self' data:",
    "font-src 'self'",
    `connect-src ${connect.join(' ')}`,
    "object-src 'none'",
    "base-uri 'self'",
    "form-action 'self'",
    // Chỉ có tác dụng khi gửi bằng tiêu đề HTTP; thẻ <meta> bỏ qua và trình duyệt còn báo lỗi nếu có chỉ thị này.
    ...(header ? ["frame-ancestors 'none'"] : []),
  ].join('; ')
}

/** Tiêu đề HTTP kèm theo khi máy chủ tĩnh cho phép đặt (xem server/README.md, mục "Tiêu đề bảo mật"). */
export function securityHeaders(apiUrl: string): Record<string, string> {
  return {
    'Content-Security-Policy': buildCsp(apiUrl),
    'X-Content-Type-Options': 'nosniff',
    'X-Frame-Options': 'DENY',
    'Referrer-Policy': 'no-referrer',
  }
}
