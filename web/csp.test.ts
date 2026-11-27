import { describe, expect, it } from 'vitest'
import { buildCsp, securityHeaders } from './csp.ts'

describe('buildCsp', () => {
  it('cùng nguồn: chỉ tin chính trang, không có nguồn ngoài', () => {
    const csp = buildCsp('/api')
    expect(csp).toContain("default-src 'self'")
    expect(csp).toContain("connect-src 'self'")
    expect(csp).not.toMatch(/https?:\/\//)
    expect(csp).toContain("object-src 'none'")
    expect(csp).toContain("frame-ancestors 'none'")
  })

  it('không cho chạy mã inline hay eval', () => {
    const script = buildCsp('/api').split('; ').find((d) => d.startsWith('script-src'))
    expect(script).toBe("script-src 'self'")
  })

  it('máy chủ ở địa chỉ khác thì cho phép đúng địa chỉ đó, kể cả kênh WebSocket', () => {
    expect(buildCsp('https://may-chu.example:8443')).toContain("connect-src 'self' https://may-chu.example:8443 wss://may-chu.example:8443")
    expect(buildCsp('http://192.168.1.5:8000')).toContain('http://192.168.1.5:8000 ws://192.168.1.5:8000')
  })

  it('bản "máy chủ giả" (không có địa chỉ) vẫn dùng được', () => {
    expect(buildCsp('')).toContain("connect-src 'self';")
  })

  it('bản trong thẻ <meta> bỏ chỉ thị chống nhúng (meta không hỗ trợ)', () => {
    expect(buildCsp('/api', { header: false })).not.toContain('frame-ancestors')
    expect(buildCsp('/api')).toContain("frame-ancestors 'none'")
  })

  it('tiêu đề HTTP có cả nosniff, chống nhúng và không gửi nguồn tham chiếu', () => {
    const h = securityHeaders('/api')
    expect(h['X-Content-Type-Options']).toBe('nosniff')
    expect(h['X-Frame-Options']).toBe('DENY')
    expect(h['Referrer-Policy']).toBe('no-referrer')
  })
})
