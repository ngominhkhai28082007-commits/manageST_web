import { describe, expect, it } from 'vitest'
import { DONUT, donutShapes, percentLabel, ringPath, sectorPath } from './donut.ts'
import type { DonutShape, Point } from './donut.ts'

const noOverlap = (shapes: DonutShape[]): boolean =>
  shapes.every((a, i) =>
    shapes.slice(i + 1).every((b) => Math.abs(a.pill.x - b.pill.x) >= DONUT.pill.width || Math.abs(a.pill.y - b.pill.y) >= DONUT.pill.height),
  )

const inside = (p: Point): boolean =>
  p.x >= DONUT.pill.width / 2 && p.x <= DONUT.width - DONUT.pill.width / 2 && p.y >= DONUT.pill.height / 2 && p.y <= DONUT.height - DONUT.pill.height / 2

describe('donutShapes', () => {
  it('không có giá trị nào thì không vẽ đoạn nào', () => {
    expect(donutShapes([])).toEqual([])
    expect(donutShapes([{ key: 'a', value: 0 }])).toEqual([])
  })

  it('bỏ qua đoạn bằng 0 và giữ nguyên thứ tự các đoạn còn lại', () => {
    const shapes = donutShapes([
      { key: 'game', value: 50 },
      { key: 'study', value: 0 },
      { key: 'fun', value: 20 },
      { key: 'rest', value: 105 },
    ])
    expect(shapes.map((s) => s.key)).toEqual(['game', 'fun', 'rest'])
  })

  it('chỉ một đoạn thì vẽ cả vòng liền một khối (có lỗ ở giữa), không phải một miếng', () => {
    const [only, ...rest] = donutShapes([{ key: 'rest', value: 240 }])
    expect(rest).toEqual([])
    expect(only!.path).toBe(ringPath())
    expect(ringPath().match(/A/g)).toHaveLength(4)
  })

  it('đoạn đầu bắt đầu ngay sau 12 giờ: nhãn của đoạn đầu nằm lệch sang phải tâm', () => {
    const [first] = donutShapes([
      { key: 'a', value: 25 },
      { key: 'b', value: 75 },
    ])
    expect(first!.dot.x).toBeGreaterThan(DONUT.cx)
    expect(first!.dot.y).toBeLessThan(DONUT.cy)
  })

  it('bộ số mẫu của Tổng quan (50, 25, 20, 40 và phần còn lại 105): năm đoạn, nhãn không đè nhau, nằm trong khung', () => {
    const shapes = donutShapes([
      { key: 'game', value: 50 },
      { key: 'study', value: 25 },
      { key: 'fun', value: 20 },
      { key: 'other', value: 40 },
      { key: 'rest', value: 105 },
    ])
    expect(shapes).toHaveLength(5)
    expect(noOverlap(shapes)).toBe(true)
    expect(shapes.every((s) => inside(s.pill))).toBe(true)
  })

  it('đoạn rất nhỏ (1%) cạnh nhau vẫn ra đường viền hợp lệ và nhãn không đè nhau', () => {
    const shapes = donutShapes([
      { key: 'a', value: 1 },
      { key: 'b', value: 1 },
      { key: 'c', value: 1 },
      { key: 'd', value: 297 },
    ])
    expect(shapes.every((s) => !s.path.includes('NaN') && s.path.startsWith('M') && s.path.endsWith('Z'))).toBe(true)
    expect(noOverlap(shapes)).toBe(true)
    expect(shapes.every((s) => inside(s.pill))).toBe(true)
  })

  it('thử 300 bộ số ngẫu nhiên (có đoạn rất nhỏ): luôn không NaN, nhãn không đè nhau và nằm trong khung', () => {
    // Bộ sinh số giả ngẫu nhiên cố định để kết quả lặp lại được.
    let seed = 12345
    const next = (): number => {
      seed = (seed * 1664525 + 1013904223) % 4294967296
      return seed / 4294967296
    }
    for (let run = 0; run < 300; run++) {
      const count = 2 + Math.floor(next() * 4)
      const slices = Array.from({ length: count }, (_, i) => ({ key: `s${i}`, value: next() < 0.3 ? 1 + next() * 3 : 10 + next() * 300 }))
      const shapes = donutShapes(slices)
      expect(shapes).toHaveLength(count)
      expect(shapes.every((s) => !s.path.includes('NaN'))).toBe(true)
      expect(noOverlap(shapes)).toBe(true)
      expect(shapes.every((s) => inside(s.pill))).toBe(true)
    }
  })
})

describe('sectorPath', () => {
  it('đoạn hẹp tự bo ít lại, không ra số lạ', () => {
    expect(sectorPath(0, 0.05)).not.toContain('NaN')
    expect(sectorPath(0, Math.PI * 1.5)).toContain('0 1 1')
  })
})

describe('percentLabel', () => {
  it('làm tròn, ghi "<1%" cho đoạn rất nhỏ, và không chia cho 0', () => {
    expect(percentLabel(50, 240)).toBe('21%')
    expect(percentLabel(1, 1000)).toBe('<1%')
    expect(percentLabel(300, 240)).toBe('125%')
    expect(percentLabel(10, 0)).toBe('0%')
  })
})
