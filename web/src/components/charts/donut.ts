// Vòng tròn dày chia đoạn, vẽ bằng SVG trong khung cố định 300 x 250 (tâm ở giữa). Mỗi đoạn là một miếng vòng bo góc,
// giữa hai đoạn có khe, và mỗi đoạn có một nhãn "viên thuốc" nằm ngoài vòng nối với đoạn bằng đường kẻ mảnh có chấm.

export const DONUT = {
  width: 300,
  height: 250,
  cx: 150,
  cy: 125,
  outer: 78,
  inner: 50,
  /** Khe giữa hai đoạn liền nhau, đo ở giữa bề dày của vòng (px). */
  gap: 6,
  /** Độ bo góc tối đa của mỗi đoạn (px). Đoạn hẹp thì tự bo ít lại. */
  corner: 7,
  pill: { width: 44, height: 22 },
} as const

const MID = (DONUT.outer + DONUT.inner) / 2
const FULL = Math.PI * 2
/** Đoạn nhỏ tới đâu cũng được vẽ rộng ít nhất chừng này (radian, ≈ 3°) để vẫn thấy một vệt màu. */
const MIN_ANGLE = 0.05
/** Mỗi lần nhãn bị chồng lên nhãn khác thì xoay thêm chừng này (radian) dọc theo vòng. */
const NUDGE = 0.05
const MAX_NUDGES = 80

export type Point = { x: number; y: number }

const round = (v: number): number => Math.round(v * 100) / 100
/** Điểm cách tâm `r`, ở góc `angle` tính từ 12 giờ, quay theo chiều kim đồng hồ. */
const polar = (r: number, angle: number): Point => ({ x: DONUT.cx + r * Math.sin(angle), y: DONUT.cy - r * Math.cos(angle) })
const at = (p: Point): string => `${round(p.x)} ${round(p.y)}`

/**
 * Đường viền một miếng vòng đi từ góc a0 tới a1 (radian), bốn góc bo tròn bằng đường cong bậc hai.
 * Độ bo tự nhỏ lại khi miếng quá hẹp, để đường viền không tự cắt nhau.
 */
export function sectorPath(a0: number, a1: number): string {
  const { outer, inner } = DONUT
  const span = a1 - a0
  const c = Math.min(DONUT.corner, (span * inner) / 2.2, (outer - inner) / 2.2)
  const big = span > Math.PI ? 1 : 0
  const p1 = polar(outer, a0 + c / outer)
  const p2 = polar(outer, a1 - c / outer)
  const c1 = polar(outer, a1)
  const p3 = polar(outer - c, a1)
  const p4 = polar(inner + c, a1)
  const c2 = polar(inner, a1)
  const p5 = polar(inner, a1 - c / inner)
  const p6 = polar(inner, a0 + c / inner)
  const c3 = polar(inner, a0)
  const p7 = polar(inner + c, a0)
  const p8 = polar(outer - c, a0)
  const c4 = polar(outer, a0)
  return (
    `M${at(p1)}A${outer} ${outer} 0 ${big} 1 ${at(p2)}Q${at(c1)} ${at(p3)}L${at(p4)}Q${at(c2)} ${at(p5)}` +
    `A${inner} ${inner} 0 ${big} 0 ${at(p6)}Q${at(c3)} ${at(p7)}L${at(p8)}Q${at(c4)} ${at(p1)}Z`
  )
}

/** Cả vòng liền một khối (khi chỉ có một đoạn): hình tròn ngoài trừ hình tròn trong, đường trong đi ngược chiều để thành lỗ. */
export function ringPath(): string {
  const { cx, cy, outer, inner } = DONUT
  return (
    `M${cx} ${cy - outer}A${outer} ${outer} 0 1 1 ${cx} ${cy + outer}A${outer} ${outer} 0 1 1 ${cx} ${cy - outer}Z` +
    `M${cx} ${cy - inner}A${inner} ${inner} 0 1 0 ${cx} ${cy + inner}A${inner} ${inner} 0 1 0 ${cx} ${cy - inner}Z`
  )
}

export type DonutSlice = { key: string; value: number }
export type DonutShape = {
  key: string
  path: string
  /** Chấm nằm giữa bề dày vòng, ở giữa đoạn. */
  dot: Point
  /** Tâm của nhãn viên thuốc. */
  pill: Point
}

const overlaps = (a: Point, b: Point): boolean => Math.abs(a.x - b.x) < DONUT.pill.width + 3 && Math.abs(a.y - b.y) < DONUT.pill.height + 3

/** Chỗ đặt nhãn ở góc `angle`: đủ xa để không đè lên vòng dù ở góc nào, và luôn nằm gọn trong khung. */
function pillAt(angle: number): Point {
  const { width, height, pill, outer } = DONUT
  const r = outer + 8 + Math.abs(Math.sin(angle)) * (pill.width / 2) + Math.abs(Math.cos(angle)) * (pill.height / 2)
  const p = polar(r, angle)
  return {
    x: Math.min(Math.max(p.x, pill.width / 2), width - pill.width / 2),
    y: Math.min(Math.max(p.y, pill.height / 2), height - pill.height / 2),
  }
}

/** Đặt nhãn ở góc giữa của đoạn; nếu đè lên nhãn đã đặt thì xoay dần theo chiều kim đồng hồ cho tới khi hết đè. */
function placePill(mid: number, placed: Point[]): Point {
  for (let i = 0; i <= MAX_NUDGES; i++) {
    const p = pillAt(mid + i * NUDGE)
    if (!placed.some((q) => overlaps(p, q))) return p
  }
  return pillAt(mid)
}

/** Hình học của các đoạn, theo thứ tự chiều kim đồng hồ từ 12 giờ. Đoạn có giá trị 0 bị bỏ; không còn đoạn nào thì trả về mảng rỗng. */
export function donutShapes(slices: DonutSlice[]): DonutShape[] {
  const live = slices.filter((s) => s.value > 0)
  const total = live.reduce((sum, s) => sum + s.value, 0)
  if (total <= 0) return []

  if (live.length === 1) {
    return [{ key: live[0]!.key, path: ringPath(), dot: polar(MID, 0), pill: pillAt(0) }]
  }

  const halfGap = DONUT.gap / MID / 2
  const placed: Point[] = []
  let done = 0
  return live.map((s) => {
    const start = (done / total) * FULL
    done += s.value
    const mid = (start + (done / total) * FULL) / 2
    let a0 = start + halfGap
    let a1 = (done / total) * FULL - halfGap
    if (a1 - a0 < MIN_ANGLE) {
      a0 = mid - MIN_ANGLE / 2
      a1 = mid + MIN_ANGLE / 2
    }
    const pill = placePill(mid, placed)
    placed.push(pill)
    return { key: s.key, path: sectorPath(a0, a1), dot: polar(MID, mid), pill }
  })
}

/** Nhãn phần trăm trong viên thuốc. Dưới 1% ghi "<1%" để không hiện "0%" cho một đoạn vẫn có dữ liệu. */
export function percentLabel(value: number, base: number): string {
  if (base <= 0 || value <= 0) return '0%'
  const percent = (value / base) * 100
  return percent < 1 ? '<1%' : `${Math.round(percent)}%`
}
