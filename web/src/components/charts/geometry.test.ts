import { describe, expect, it } from 'vitest'
import { filledHeight, prismFaces, quotaNote, tubeLayout, usageShare } from './geometry.ts'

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

describe('tubeLayout', () => {
  it('chia khung thành các ô bằng nhau và đặt tâm mỗi ống giữa ô của nó', () => {
    const l = tubeLayout(7)
    expect(l.centerOf(0)).toBeCloseTo(l.left + l.slot / 2)
    expect(l.centerOf(6)).toBeCloseTo(l.left + l.slot * 6.5)
    expect(l.height).toBeCloseTo(l.base - l.sideTop)
  })

  it('ống không rộng quá 44px và mặt trên cao bằng nửa chiều rộng, kể cả khi chỉ có ít ống', () => {
    const one = tubeLayout(1)
    expect(one.half).toBe(22)
    expect(one.depth).toBe(11)
  })

  it('số ống bằng 0 không làm chia cho 0', () => {
    expect(Number.isFinite(tubeLayout(0).slot)).toBe(true)
  })

  it('7 ngày: đủ ba dòng nhãn dưới mọi ống', () => {
    const l = tubeLayout(7)
    expect(l.sparse).toBe(false)
    expect(Array.from({ length: 7 }, (_, i) => l.hasLabel(i))).toEqual(Array(7).fill(true))
  })

  it('30 ngày: ống mảnh lại, nhãn thưa mỗi 5 ngày và luôn có ống cuối (hôm nay), khung thấp hơn', () => {
    const l = tubeLayout(30)
    expect(l.sparse).toBe(true)
    expect(l.half).toBeLessThan(6)
    expect(l.view.height).toBeLessThan(tubeLayout(7).view.height)
    const labelled = Array.from({ length: 30 }, (_, i) => i).filter((i) => l.hasLabel(i))
    expect(labelled).toEqual([0, 5, 10, 15, 20, 25, 29])
  })
})

describe('usageShare', () => {
  it('làm tròn phần trăm bình thường', () => {
    expect(usageShare(135, 240)).toEqual({ over: false, label: '56%' })
    expect(usageShare(225, 240)).toEqual({ over: false, label: '94%' })
    expect(usageShare(0, 240)).toEqual({ over: false, label: '0%' })
  })

  it('vượt quota thì luôn lớn hơn 100%, dù chỉ vượt một phút trên quota rất lớn', () => {
    expect(usageShare(300, 240)).toEqual({ over: true, label: '125%' })
    expect(usageShare(1441, 1440)).toEqual({ over: true, label: '101%' })
  })

  it('chưa đặt quota: có dùng thì ghi Vượt, không dùng thì gạch ngang', () => {
    expect(usageShare(10, 0)).toEqual({ over: true, label: 'Vượt' })
    expect(usageShare(0, 0)).toEqual({ over: false, label: '—' })
  })
})

describe('filledHeight', () => {
  it('theo tỉ lệ với quota, đầy ống khi vượt, và 0 khi không dùng', () => {
    expect(filledHeight(120, 240, 200)).toBe(100)
    expect(filledHeight(300, 240, 200)).toBe(200)
    expect(filledHeight(0, 240, 200)).toBe(0)
  })

  it('dùng rất ít vẫn còn một lớp màu thấy được', () => {
    expect(filledHeight(1, 240, 200)).toBe(4)
  })
})
