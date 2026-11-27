import { describe, expect, it } from 'vitest'
import { qrPath } from './qr.ts'

describe('qrPath', () => {
  const uri = 'otpauth://totp/Gi%E1%BB%9D%20Xanh%3Aan.me?secret=JBSWY3DPEHPK3PXP&issuer=Gi%E1%BB%9D%20Xanh&algorithm=SHA1&digits=6&period=30'

  it('vẽ ma trận vuông có phiên bản đủ chứa đường dẫn otpauth', () => {
    const { count, path } = qrPath(uri)
    expect(count).toBeGreaterThanOrEqual(21)
    expect((count - 17) % 4).toBe(0) // cạnh mã QR luôn là 17 + 4 × phiên bản
    expect(path.startsWith('M')).toBe(true)
  })

  it('cùng nội dung thì cùng hình, nội dung khác thì hình khác', () => {
    expect(qrPath(uri)).toEqual(qrPath(uri))
    expect(qrPath(uri).path).not.toBe(qrPath(uri.replace('JBSWY3DPEHPK3PXP', 'GEZDGNBVGY3TQOJQ')).path)
  })

  it('ba góc có ô định vị: góc trên trái là ô đen', () => {
    expect(qrPath(uri).path.includes('M0 0h1v1h-1z')).toBe(true)
  })
})
