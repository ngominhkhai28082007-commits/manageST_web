import { describe, expect, it } from 'vitest'
import { prismFaces, quotaNote } from './geometry.ts'

describe('prismFaces', () => {
  const faces = prismFaces(100, 20, 10, 50, 150)

  it('mặt trái và mặt phải gặp nhau ở cạnh giữa phía trước (x = tâm)', () => {
    expect(faces.left).toBe('80,50 100,60 100,160 80,150')
    expect(faces.right).toBe('100,60 120,50 120,150 100,160')
  })

  it('mặt trên là hình thoi quanh mép trên: đỉnh sau nằm cao hơn mép một "depth", đỉnh trước thấp hơn một "depth"', () => {
    expect(faces.top).toBe('80,50 100,40 120,50 100,60')
  })

  it('khối rất thấp (mép trên trùng mép dưới) vẫn ra đủ ba mặt, không lỗi', () => {
    const flat = prismFaces(100, 20, 10, 150, 150)
    expect(flat.left).toBe('80,150 100,160 100,160 80,150')
    expect(flat.top).toBe('80,150 100,140 120,150 100,160')
  })
})

describe('quotaNote', () => {
  it('nói rõ vượt quota, chưa đặt quota, và phần trăm thường', () => {
    expect(quotaNote(135, 240)).toBe('Quota 4g00 · 56%')
    expect(quotaNote(300, 240)).toBe('Quota 4g00 · vượt quota')
    expect(quotaNote(10, 0)).toBe('Chưa đặt quota')
  })
})
