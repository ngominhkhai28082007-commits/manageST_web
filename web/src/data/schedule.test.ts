import { describe, expect, it } from 'vitest'
import { dayRuns } from './schedule.ts'
import { createSeed } from './seed.ts'
import type { Schedule } from './types.ts'

const schedules = createSeed().policies['child-an']!.schedules

describe('dayRuns: thanh "Hôm nay sẽ như thế này"', () => {
  it('Thứ Năm: ngủ 0-7h, được dùng 7-19h, giờ học 19-21h, ngủ 21-24h', () => {
    const runs = dayRuns(schedules, 'T5')
    expect(runs.map((r) => [r.kind, r.start, r.end])).toEqual([
      ['lock', 0, 420],
      ['free', 420, 1140],
      ['study', 1140, 1260],
      ['lock', 1260, 1440],
    ])
  })

  it('mọi đoạn nối liền nhau và phủ đủ 24 giờ', () => {
    for (const day of ['T2', 'T5', 'T6', 'T7', 'CN'] as const) {
      const runs = dayRuns(schedules, day)
      expect(runs[0]!.start).toBe(0)
      expect(runs.at(-1)!.end).toBe(1440)
      runs.slice(1).forEach((r, i) => expect(r.start).toBe(runs[i]!.end))
    }
  })

  it('khóa máy đè lên chặn trò chơi khi hai khung chồng nhau', () => {
    const overlapping: Schedule[] = [
      { id: 'a', name: 'Học', kind: 'block-games', from: '19:00', to: '22:00', days: ['T5'] },
      { id: 'b', name: 'Ngủ', kind: 'lock', from: '21:00', to: '07:00', days: ['T5'] },
    ]
    expect(dayRuns(overlapping, 'T5').find((r) => r.start === 1140)).toMatchObject({ kind: 'study', end: 1260 })
  })

  it('ngày không có khung nào thì cả ngày là giờ được dùng', () => {
    const runs = dayRuns([{ id: 'x', name: 'Chỉ T2', kind: 'lock', from: '21:00', to: '07:00', days: ['T2'] }], 'T3')
    expect(runs).toEqual([{ kind: 'free', start: 0, end: 1440, label: 'Được dùng (tính vào quota)' }])
  })
})
