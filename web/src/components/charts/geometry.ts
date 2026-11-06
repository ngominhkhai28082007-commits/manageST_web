import { formatShortHours } from '../../lib/time.ts'

// Biểu đồ cột vẽ bằng SVG trong một khung cố định 482 x 270; trình duyệt tự co giãn theo chiều rộng thẻ.
export const CHART = { width: 482, height: 270, left: 36, right: 476, top: 14, base: 224 } as const

export type Scale = {
  /** Số phút ở vạch cao nhất của trục. */
  max: number
  /** Số phút tại mỗi vạch kẻ ngang (0, 60, 120...). */
  ticks: number[]
  /** Đổi số phút thành toạ độ y (0 phút nằm sát đáy). */
  y: (minutes: number) => number
}

/** Trục tung theo giờ, một trục duy nhất cho cả cột và đường quota. Vạch cách nhau 1 giờ, hoặc 2 giờ nếu cột cao quá 6 giờ. */
export function makeScale(peakMinutes: number): Scale {
  const step = peakMinutes > 360 ? 120 : 60
  const max = Math.max(step, Math.ceil(peakMinutes / step) * step)
  const ticks = Array.from({ length: max / step + 1 }, (_, i) => i * step)
  const span = CHART.base - CHART.top
  return { max, ticks, y: (minutes) => CHART.base - (Math.min(Math.max(minutes, 0), max) / max) * span }
}

/** Chia chiều ngang thành `count` ô bằng nhau; `centerOf(i)` là tâm của ô thứ i. */
export function slotsOf(count: number) {
  const slot = (CHART.right - CHART.left) / Math.max(count, 1)
  return { slot, centerOf: (i: number) => CHART.left + slot * (i + 0.5) }
}

/** Đường viền của một cột có hai góc trên bo tròn. Cột thấp hơn 4px thì bo vừa đủ để không méo. */
export function columnPath(x: number, width: number, top: number, bottom: number, round = true): string {
  const height = bottom - top
  if (height <= 0) return ''
  const r = round ? Math.min(4, height, width / 2) : 0
  const right = x + width
  return `M${x} ${bottom}V${top + r}Q${x} ${top} ${x + r} ${top}H${right - r}Q${right} ${top} ${right} ${top + r}V${bottom}Z`
}

/**
 * Ba mặt nhìn thấy của một khối hộp đặt đứng, nhìn chéo (kiểu isometric): mặt trái, mặt phải và mặt trên.
 * `sideTop` và `sideBottom` là toạ độ y của mép trên và mép dưới của hai mặt bên (ở hai cạnh trái, phải);
 * `depth` là nửa chiều cao của hình thoi mặt trên, cũng là độ "nhô xuống" của cạnh giữa phía trước.
 * Trả về chuỗi toạ độ dùng thẳng cho thẻ <polygon>.
 */
export function prismFaces(cx: number, halfWidth: number, depth: number, sideTop: number, sideBottom: number) {
  const left = cx - halfWidth
  const right = cx + halfWidth
  const points = (...p: Array<[number, number]>) => p.map(([x, y]) => `${x},${y}`).join(' ')
  return {
    left: points([left, sideTop], [cx, sideTop + depth], [cx, sideBottom + depth], [left, sideBottom]),
    right: points([cx, sideTop + depth], [right, sideTop], [right, sideBottom], [cx, sideBottom + depth]),
    top: points([left, sideTop], [cx, sideTop - depth], [right, sideTop], [cx, sideTop + depth]),
  }
}

// ---- Biểu đồ ống khối (7 ngày): cả ống là quota của ngày, phần màu là phần đã dùng ----------------------------------

const TUBE_VIEW = { width: CHART.width, height: 284 } as const
const TUBE_PAD = 8
/** Toạ độ y của đỉnh sau của ống. Chừa phía trên cho khung thông tin khi rê chuột. */
const TUBE_TOP = 28
/** Toạ độ y của mép dưới hai mặt bên của ống. */
const TUBE_BASE = 214
/** Phần nhô thấp nhất cho một ngày có dùng máy, để ngày dùng rất ít vẫn thấy được một lớp màu. */
const MIN_FILL = 4

/** Bố cục của `count` ống nằm ngang trong khung vẽ: mỗi ống một ô, rộng tối đa 44px, nhìn chéo nên mặt trên cao bằng nửa chiều rộng. */
export function tubeLayout(count: number) {
  const slot = (TUBE_VIEW.width - TUBE_PAD * 2) / Math.max(count, 1)
  const half = Math.min(22, slot * 0.34)
  const depth = half * 0.5
  const sideTop = TUBE_TOP + depth
  return {
    view: TUBE_VIEW,
    slot,
    /** Mép trái của ô đầu tiên. */
    left: TUBE_PAD,
    centerOf: (i: number) => TUBE_PAD + slot * (i + 0.5),
    half,
    depth,
    top: TUBE_TOP,
    sideTop,
    base: TUBE_BASE,
    /** Chiều cao của cả ống (từ mép trên tới mép dưới của mặt bên) = 100% quota. */
    height: TUBE_BASE - sideTop,
  }
}

/** Phần trăm đã dùng của một ngày. Vượt quota (hoặc quota 0 mà vẫn có dùng) thì `over` là true và số luôn lớn hơn 100%. */
export function usageShare(used: number, quota: number): { over: boolean; label: string } {
  const over = used > quota
  if (quota <= 0) return { over, label: over ? 'Vượt' : '—' }
  const percent = (used / quota) * 100
  return { over, label: `${over ? Math.ceil(percent) : Math.round(percent)}%` }
}

/** Chiều cao phần màu (px) trong ống: vượt quota thì đầy ống, không dùng thì 0, còn lại theo tỉ lệ (tối thiểu vài px để vẫn thấy). */
export function filledHeight(used: number, quota: number, tubeHeight: number): number {
  if (used > quota) return tubeHeight
  if (used <= 0) return 0
  return Math.max((used / quota) * tubeHeight, MIN_FILL)
}

/** Dòng nhỏ trong chú giải khi di chuột: "Quota 4g00 · 56%". Dùng quá quota thì nói thẳng là vượt. */
export function quotaNote(minutes: number, quota: number): string {
  if (quota <= 0) return 'Chưa đặt quota'
  const text = `Quota ${formatShortHours(quota)}`
  return minutes > quota ? `${text} · vượt quota` : `${text} · ${Math.round((minutes / quota) * 100)}%`
}
