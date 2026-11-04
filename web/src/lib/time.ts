// Các hàm xử lý giờ cho cả phụ huynh lẫn trẻ.
// Chuỗi ISO không có chữ Z (ví dụ "2026-10-22T20:30:00") luôn được hiểu là giờ địa phương.

export type DayKey = 'T2' | 'T3' | 'T4' | 'T5' | 'T6' | 'T7' | 'CN'

/** Thứ tự một tuần theo cách nói của người Việt: bắt đầu từ Thứ Hai. */
export const DAY_KEYS: readonly DayKey[] = ['T2', 'T3', 'T4', 'T5', 'T6', 'T7', 'CN']

/** Tên đầy đủ của từng thứ, dùng ở tiêu đề ("Hôm nay · Thứ Năm"). */
export const DAY_NAMES: Record<DayKey, string> = {
  T2: 'Thứ Hai',
  T3: 'Thứ Ba',
  T4: 'Thứ Tư',
  T5: 'Thứ Năm',
  T6: 'Thứ Sáu',
  T7: 'Thứ Bảy',
  CN: 'Chủ nhật',
}

// Date.getDay() trả 0 = Chủ nhật ... 6 = Thứ Bảy
const DAY_BY_JS_INDEX: readonly DayKey[] = ['CN', 'T2', 'T3', 'T4', 'T5', 'T6', 'T7']

const pad = (n: number): string => String(n).padStart(2, '0')

const ISO_PATTERN = /^(\d{4})-(\d{2})-(\d{2})(?:T(\d{2}):(\d{2})(?::(\d{2}))?)?$/

/** Tách chuỗi ISO bằng tay để không phụ thuộc cách mỗi trình duyệt hiểu chuỗi không có múi giờ. */
function parse(iso: string): Date {
  const m = ISO_PATTERN.exec(iso)
  if (!m) throw new Error(`Chuỗi giờ không hợp lệ: "${iso}"`)
  const [, y, mo, d, h = '0', mi = '0', s = '0'] = m
  return new Date(Number(y), Number(mo) - 1, Number(d), Number(h), Number(mi), Number(s))
}

function toIso(d: Date): string {
  return (
    `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())}` +
    `T${pad(d.getHours())}:${pad(d.getMinutes())}:${pad(d.getSeconds())}`
  )
}

/** Có phải một chuỗi ISO dùng được không (để kiểm tra dữ liệu từ bên ngoài). */
export function isValidIso(iso: string): boolean {
  return ISO_PATTERN.test(iso) && !Number.isNaN(parse(iso).getTime())
}

export function dayKeyOf(iso: string): DayKey {
  return DAY_BY_JS_INDEX[parse(iso).getDay()]!
}

/** "2026-10-22T20:30:00" -> "2026-10-22" */
export function dateOf(iso: string): string {
  return toIso(parse(iso)).slice(0, 10)
}

/** Dời một ngày "YYYY-MM-DD" đi n ngày (n âm là lùi). */
export function shiftDays(date: string, n: number): string {
  const d = parse(date)
  d.setDate(d.getDate() + n)
  return toIso(d).slice(0, 10)
}

export function addMinutes(iso: string, min: number): string {
  const d = parse(iso)
  d.setMinutes(d.getMinutes() + min)
  return toIso(d)
}

/** Số phút từ mốc `from` tới mốc `to` (âm nếu `to` đứng trước). */
export function diffMinutes(from: string, to: string): number {
  return Math.round((parse(to).getTime() - parse(from).getTime()) / 60_000)
}

/** Số phút đã trôi qua kể từ 00:00 của ngày trong chuỗi ISO. */
export function minuteOfDay(iso: string): number {
  const d = parse(iso)
  return d.getHours() * 60 + d.getMinutes()
}

/** "21:00" -> 1260 */
export function minutesOfDay(hhmm: string): number {
  const [h = '0', m = '0'] = hhmm.split(':')
  return Number(h) * 60 + Number(m)
}

/** 135 -> "2 giờ 15 phút". Số âm hoặc lẻ được đưa về giá trị hợp lệ để không bao giờ hiện "-15 phút". */
export function formatDuration(min: number): string {
  const n = Math.max(0, Math.round(min))
  const h = Math.floor(n / 60)
  const m = n % 60
  if (h === 0) return `${m} phút`
  if (m === 0) return `${h} giờ`
  return `${h} giờ ${m} phút`
}

/** 210 -> "3g30" (dùng trên trục biểu đồ và nhãn cột). */
export function formatShortHours(min: number): string {
  const n = Math.max(0, Math.round(min))
  return `${Math.floor(n / 60)}g${pad(n % 60)}`
}

/** "20:30" */
export function formatClock(iso: string): string {
  const d = parse(iso)
  return `${pad(d.getHours())}:${pad(d.getMinutes())}`
}

/** "22/10" */
export function formatDate(iso: string): string {
  const d = parse(iso)
  return `${pad(d.getDate())}/${pad(d.getMonth() + 1)}`
}

const MS_PER_DAY = 86_400_000

/** Số ngày lịch giữa hai thời điểm (không tính giờ), dùng UTC để không bị lệch giờ mùa hè. */
function calendarDaysBetween(from: Date, to: Date): number {
  const a = Date.UTC(from.getFullYear(), from.getMonth(), from.getDate())
  const b = Date.UTC(to.getFullYear(), to.getMonth(), to.getDate())
  return Math.round((b - a) / MS_PER_DAY)
}

/** Nói một mốc thời gian theo cách tự nhiên: "5 phút trước", "Hôm qua 21:10", "T3 19:40", "01/10 20:15". */
export function formatWhen(iso: string, nowIso: string): string {
  const at = parse(iso)
  const now = parse(nowIso)
  const diffMin = Math.floor((now.getTime() - at.getTime()) / 60_000)
  if (diffMin >= 0 && diffMin < 60) return diffMin === 0 ? 'Vừa xong' : `${diffMin} phút trước`

  const clock = formatClock(iso)
  const days = calendarDaysBetween(at, now)
  if (days === 0) return `Hôm nay ${clock}`
  if (days === 1) return `Hôm qua ${clock}`
  if (days >= 2 && days <= 6) return `${dayKeyOf(iso)} ${clock}`
  return `${formatDate(iso)} ${clock}`
}
