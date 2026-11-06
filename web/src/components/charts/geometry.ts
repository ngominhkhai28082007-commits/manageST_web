import { formatShortHours } from '../../lib/time.ts'

// Biểu đồ ống khối vẽ bằng SVG trong một khung cố định rộng 482; trình duyệt tự co giãn theo chiều rộng thẻ.
export const CHART = { width: 482 } as const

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

// ---- Biểu đồ ống khối (7 và 30 ngày): cả ống là quota của ngày, phần màu là phần đã dùng ------------------------------

const TUBE_VIEW = { width: CHART.width, height: 284 } as const
/** Chiều cao khung khi dưới mỗi ống chỉ còn một dòng nhãn (nhiều ống). */
const SPARSE_VIEW_HEIGHT = 250
/** Từ chừng này ống trở lên mỗi ô chỉ rộng cỡ 15px, không đủ chỗ cho ba dòng nhãn dưới mỗi ống. */
const FULL_LABEL_MAX = 14
/** Khi nhãn thưa: cứ mỗi chừng này ống thì ghi ngày một lần (cộng thêm ống cuối, là hôm nay). */
const LABEL_EVERY = 5
const TUBE_PAD = 8
/** Toạ độ y của đỉnh sau của ống. Chừa phía trên cho khung thông tin khi rê chuột. */
const TUBE_TOP = 28
/** Toạ độ y của mép dưới hai mặt bên của ống. */
const TUBE_BASE = 214
/** Phần nhô thấp nhất cho một ngày có dùng máy, để ngày dùng rất ít vẫn thấy được một lớp màu. */
const MIN_FILL = 4

/**
 * Bố cục của `count` ống nằm ngang trong khung vẽ: mỗi ống một ô, rộng tối đa 44px, nhìn chéo nên mặt trên cao bằng nửa chiều rộng.
 * Nhiều ống (30 ngày) thì ống mảnh lại và nhãn thưa: chỉ ghi tên ngày dưới một số ống, phần trăm và giờ xem khi rê chuột.
 */
export function tubeLayout(count: number) {
  const slot = (TUBE_VIEW.width - TUBE_PAD * 2) / Math.max(count, 1)
  const half = Math.min(22, slot * 0.34)
  const depth = half * 0.5
  const sideTop = TUBE_TOP + depth
  const sparse = count > FULL_LABEL_MAX
  return {
    view: sparse ? { ...TUBE_VIEW, height: SPARSE_VIEW_HEIGHT } : TUBE_VIEW,
    /** Nhãn thưa: chỉ một dòng (tên ngày) và chỉ dưới một số ống. */
    sparse,
    /** Ống thứ i có nhãn dưới đáy không. */
    hasLabel: (i: number) => !sparse || i % LABEL_EVERY === 0 || i === count - 1,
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
