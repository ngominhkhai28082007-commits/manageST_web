import { DAY_KEYS, dayKeyOf, minuteOfDay, minutesOfDay } from '../lib/time.ts'
import type { DayKey } from '../lib/time.ts'
import type { Schedule } from './types.ts'

export type Interval = readonly [start: number, end: number]

const MINUTES_PER_DAY = 1440

/**
 * Khung giờ trong một ngày được chọn, tính bằng phút từ 00:00.
 * Khung đi qua nửa đêm (21:00 → 07:00) thì ngày đó bị khóa cả buổi sáng sớm (0 → 07:00) lẫn buổi tối (21:00 → 24:00).
 * Cách hiểu này khớp với thanh "Hôm nay sẽ như thế này" trong màn Quota.
 */
export function windowsOf(s: Schedule): Interval[] {
  const from = minutesOfDay(s.from)
  const to = minutesOfDay(s.to)
  if (from < to) return [[from, to]]
  return [
    [from, MINUTES_PER_DAY],
    [0, to],
  ]
}

function intervalsOverlap(a: Interval, b: Interval): boolean {
  return a[0] < b[1] && b[0] < a[1]
}

/** Hai khung giờ có chạm nhau ở ngày nào đó không? Dùng để cảnh báo khi phụ huynh thêm khung chồng nhau. */
export function isScheduleOverlap(a: Schedule, b: Schedule): boolean {
  const sharedDay = DAY_KEYS.some((d) => a.days.includes(d) && b.days.includes(d))
  if (!sharedDay) return false
  const wa = windowsOf(a)
  const wb = windowsOf(b)
  return wa.some((x) => wb.some((y) => intervalsOverlap(x, y)))
}

/** Khung giờ này có đang hiệu lực vào thời điểm `nowIso` không? */
export function isScheduleActive(s: Schedule, nowIso: string): boolean {
  if (!s.days.includes(dayKeyOf(nowIso))) return false
  const m = minuteOfDay(nowIso)
  return windowsOf(s).some(([start, end]) => m >= start && m < end)
}

// ---- ma trận 7×48 (đề F1.2): 7 ngày × 48 ô nửa giờ ----------------------------------------------------

export const GRID_CELLS = 48
const CELL_MINUTES = MINUTES_PER_DAY / GRID_CELLS
/** Một ô tính là bị phủ khi khung giờ phủ ít nhất nửa ô. */
const HALF_CELL = CELL_MINUTES / 2

/** Hàng = một ngày theo thứ tự DAY_KEYS (T2 đến CN), cột = ô nửa giờ từ 00:00. */
export type Grid = boolean[][]

function coveredGrid(schedules: Schedule[]): Grid {
  return DAY_KEYS.map((day) => {
    const covered = new Array<number>(GRID_CELLS).fill(0)
    for (const s of schedules.filter((x) => x.days.includes(day))) {
      for (const [start, end] of windowsOf(s)) {
        for (let cell = 0; cell < GRID_CELLS; cell += 1) {
          const overlap = Math.min(end, (cell + 1) * CELL_MINUTES) - Math.max(start, cell * CELL_MINUTES)
          if (overlap > 0) covered[cell] = (covered[cell] ?? 0) + overlap
        }
      }
    }
    return covered.map((minutes) => minutes >= HALF_CELL)
  })
}

/** Những ô máy bị khóa (các khung `lock`). */
export const lockGrid = (schedules: Schedule[]): Grid => coveredGrid(schedules.filter((s) => s.kind === 'lock'))

/** Những ô đang chặn trò chơi (các khung `block-games`), chỉ để vẽ. */
export const studyGrid = (schedules: Schedule[]): Grid => coveredGrid(schedules.filter((s) => s.kind === 'block-games'))

const clock = (cell: number): string => {
  const minutes = (cell % GRID_CELLS) * CELL_MINUTES
  return `${String(Math.floor(minutes / 60)).padStart(2, '0')}:${String(minutes % 60).padStart(2, '0')}`
}

/** Các đoạn ô liền nhau của một ngày, dạng [từ ô, tới ô) */
function cellRuns(row: boolean[]): [number, number][] {
  const runs: [number, number][] = []
  for (let cell = 0; cell < GRID_CELLS; cell += 1) {
    if (!row[cell]) continue
    const last = runs.at(-1)
    if (last && last[1] === cell) last[1] = cell + 1
    else runs.push([cell, cell + 1])
  }
  return runs
}

/**
 * Một ngày thành các khung (từ ô, tới ô). Đoạn tối chạm nửa đêm và đoạn sáng sớm của cùng ngày gộp thành một khung qua nửa đêm
 * (21:00 → 07:00), đúng cách `windowsOf` hiểu. Cả ngày bị khóa thì tách đôi, vì giờ bắt đầu và giờ kết thúc không được giống nhau.
 */
function dayWindows(row: boolean[]): [number, number][] {
  const runs = cellRuns(row)
  if (runs.length === 1 && runs[0]![0] === 0 && runs[0]![1] === GRID_CELLS) return [[0, GRID_CELLS / 2], [GRID_CELLS / 2, GRID_CELLS]]
  const first = runs[0]
  const last = runs.at(-1)
  if (runs.length >= 2 && first![0] === 0 && last![1] === GRID_CELLS) return [[last![0], first![1]], ...runs.slice(1, -1)]
  return runs
}

/**
 * Dựng lại các khung `lock` từ ma trận: ngày nào có cùng khung giờ thì gộp thành một khung. Khung nào trùng giờ với khung cũ
 * thì giữ tên và mã cũ, để sửa vài ô không làm mất "Giờ ngủ ngày thường". Độ phân giải là nửa giờ (cột 48 ô của đề).
 */
export function lockSchedulesFromGrid(grid: Grid, existing: Schedule[]): Schedule[] {
  const byWindow = new Map<string, Schedule>()
  grid.forEach((row, dayIndex) => {
    for (const [from, to] of dayWindows(row)) {
      const key = `${clock(from)}-${clock(to)}`
      const day = DAY_KEYS[dayIndex]!
      const found = byWindow.get(key)
      if (found) found.days.push(day)
      else byWindow.set(key, { id: '', name: '', kind: 'lock', from: clock(from), to: clock(to), days: [day] })
    }
  })
  const olds = existing.filter((s) => s.kind === 'lock')
  return [...byWindow.values()]
    .map((s) => {
      const old = olds.find((o) => o.from === s.from && o.to === s.to)
      return old
        ? { ...s, id: old.id, name: old.name }
        : { ...s, id: `khoa-${s.from.replace(':', '')}-${s.to.replace(':', '')}`, name: `Khóa ${s.from} đến ${s.to}` }
    })
    .sort((a, b) => a.from.localeCompare(b.from) || a.to.localeCompare(b.to))
}

export type RunKind = 'free' | 'lock' | 'study'
export type Run = { kind: RunKind; start: number; end: number; label: string }

/**
 * Chia một ngày thành các đoạn liên tiếp để vẽ thanh "Hôm nay sẽ như thế này".
 * Khóa máy thắng chặn trò chơi (đang khóa thì chặn gì cũng vô nghĩa), phần còn lại là giờ được dùng.
 */
export function dayRuns(schedules: Schedule[], day: DayKey): Run[] {
  const active = schedules.filter((s) => s.days.includes(day))
  const cells: (RunKind | null)[] = Array.from({ length: MINUTES_PER_DAY }, () => null)

  // Gán từ yếu sang mạnh để lần sau đè lần trước: chặn trò chơi trước, khóa máy sau.
  for (const kind of ['study', 'lock'] as const) {
    for (const s of active.filter((x) => (x.kind === 'lock') === (kind === 'lock'))) {
      for (const [start, end] of windowsOf(s)) {
        for (let m = start; m < end; m += 1) cells[m] = kind
      }
    }
  }

  const label: Record<RunKind, string> = { free: 'Được dùng (tính vào quota)', lock: 'Ngủ', study: 'Học' }
  const runs: Run[] = []
  for (let m = 0; m < MINUTES_PER_DAY; m += 1) {
    const kind = cells[m] ?? 'free'
    const last = runs.at(-1)
    if (last && last.kind === kind) last.end = m + 1
    else runs.push({ kind, start: m, end: m + 1, label: label[kind] })
  }
  return runs
}
