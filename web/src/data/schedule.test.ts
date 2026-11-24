import { describe, expect, it } from 'vitest'
import { DAY_KEYS } from '../lib/time.ts'
import { dayRuns, GRID_CELLS, lockGrid, lockSchedulesFromGrid, studyGrid } from './schedule.ts'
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

describe('ma trận 7×48 của lịch tuần (đề F1.2)', () => {
  const T5 = DAY_KEYS.indexOf('T5')
  const T6 = DAY_KEYS.indexOf('T6')
  const lockCells = (grid: boolean[][], day: number) => grid[day]!.flatMap((on, i) => (on ? [i] : []))

  it('có 7 hàng, mỗi hàng 48 ô nửa giờ', () => {
    const grid = lockGrid(schedules)
    expect(grid).toHaveLength(7)
    expect(grid.every((row) => row.length === GRID_CELLS && GRID_CELLS === 48)).toBe(true)
  })

  it('Thứ Năm khóa từ 0 đến 7h và từ 21h; Thứ Sáu khóa từ 0 đến 8h và từ 22h', () => {
    const grid = lockGrid(schedules)
    expect(lockCells(grid, T5)).toEqual([...Array(14).keys(), ...[42, 43, 44, 45, 46, 47]])
    expect(lockCells(grid, T6)).toEqual([...Array(16).keys(), ...[44, 45, 46, 47]])
  })

  it('giờ học (chặn trò chơi) nằm ở ma trận riêng và không lẫn vào ô khóa', () => {
    expect(studyGrid(schedules)[T5]!.flatMap((on, i) => (on ? [i] : []))).toEqual([38, 39, 40, 41])
  })

  it('đổi ma trận trở lại khung giờ thì giữ nguyên tên và mã của khung cũ, khóa y hệt', () => {
    const back = lockSchedulesFromGrid(lockGrid(schedules), schedules)
    expect(back.map((s) => [s.id, s.name, s.from, s.to, s.days])).toEqual([
      ['sch-sleep-weekday', 'Giờ ngủ ngày thường', '21:00', '07:00', ['T2', 'T3', 'T4', 'T5', 'CN']],
      ['sch-sleep-weekend', 'Giờ ngủ cuối tuần', '22:00', '08:00', ['T6', 'T7']],
    ])
    expect(lockGrid([...back, ...schedules.filter((s) => s.kind !== 'lock')])).toEqual(lockGrid(schedules))
  })

  it('bật thêm một ô thì có thêm đúng một khung giờ mới cho ngày đó', () => {
    const grid = lockGrid(schedules)
    grid[T5]![24] = true // 12:00 đến 12:30
    const next = lockSchedulesFromGrid(grid, schedules)
    expect(next.find((s) => s.from === '12:00')).toMatchObject({ to: '12:30', kind: 'lock', days: ['T5'] })
    expect(lockCells(lockGrid(next), T5)).toContain(24)
    expect(next.find((s) => s.id === 'sch-sleep-weekday')!.days).toEqual(['T2', 'T3', 'T4', 'T5', 'CN']) // giờ ngủ không đổi
    expect(next).toHaveLength(3)
  })

  it('cả ngày bị khóa vẫn ra khung giờ hợp lệ (giờ bắt đầu khác giờ kết thúc) và khóa đủ 24 giờ', () => {
    const grid = DAY_KEYS.map(() => Array.from({ length: GRID_CELLS }, () => false))
    grid[T5] = grid[T5]!.map(() => true)
    const next = lockSchedulesFromGrid(grid, [])
    expect(next.every((s) => s.from !== s.to)).toBe(true)
    expect(lockGrid(next)[T5]!.every(Boolean)).toBe(true)
    expect(lockGrid(next).filter((_, i) => i !== T5).flat().some(Boolean)).toBe(false)
  })

  it('xóa hết ô thì không còn khung khóa nào, còn khung chặn trò chơi thì ở nguyên (do hàm gọi giữ)', () => {
    const empty = DAY_KEYS.map(() => Array.from({ length: GRID_CELLS }, () => false))
    expect(lockSchedulesFromGrid(empty, schedules)).toEqual([])
  })
})
