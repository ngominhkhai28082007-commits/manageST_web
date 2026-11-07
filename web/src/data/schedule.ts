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
