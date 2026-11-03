import { DAY_KEYS, dayKeyOf, minuteOfDay, minutesOfDay } from '../lib/time.ts'
import type { Schedule } from './types.ts'

type Interval = readonly [start: number, end: number]

const MINUTES_PER_DAY = 1440

/**
 * Khung giờ trong một ngày được chọn, tính bằng phút từ 00:00.
 * Khung đi qua nửa đêm (21:00 → 07:00) thì ngày đó bị khóa cả buổi sáng sớm (0 → 07:00) lẫn buổi tối (21:00 → 24:00).
 * Cách hiểu này khớp với thanh "Hôm nay sẽ như thế này" trong màn Quota.
 */
function windowsOf(s: Schedule): Interval[] {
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
