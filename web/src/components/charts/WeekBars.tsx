import { cn } from '../../lib/cn.ts'
import { formatShortHours } from '../../lib/time.ts'
import { CHART, prismFaces, quotaNote } from './geometry.ts'
import { Legend, LegendItem, Swatch, Tip } from './parts.tsx'

type Day = { label: string; minutes: number; quota: number }

type Props = {
  days: Day[]
  /** Tô đậm ống cuối (hôm nay), các ống trước nhạt hơn. */
  highlightLast?: boolean
}

// Khung vẽ 482 x 284; trình duyệt tự co giãn theo chiều rộng thẻ. Ống nằm giữa TOP và BASE, ba dòng nhãn nằm dưới đáy ống.
const VIEW = { width: CHART.width, height: 284 }
const PAD = 8
/** Toạ độ y của đỉnh sau của ống. Chừa phía trên cho khung thông tin khi rê chuột. */
const TOP = 28
/** Toạ độ y của mép dưới hai mặt bên của ống. */
const BASE = 214
/** Phần nhô thấp nhất cho một ngày có dùng máy, để ngày dùng rất ít vẫn thấy được một lớp màu. */
const MIN_FILL = 4

/**
 * Mỗi ngày là một ống khối: cả ống là quota của ngày đó (100%), phần tô màu là phần đã dùng, phần trăm ghi dưới ống.
 * Dùng vượt quota thì ống đầy, chuyển màu cảnh báo và số phần trăm lớn hơn 100%, để phần màu không bao giờ tràn ra ngoài ống.
 * Vẽ bằng SVG (ba mặt: trái, phải, trên) nên sắc nét ở mọi kích cỡ và dùng màu của ứng dụng.
 */
export function WeekBars({ days, highlightLast = true }: Props) {
  if (days.length === 0) return null
  const slot = (VIEW.width - PAD * 2) / days.length
  const centerOf = (i: number) => PAD + slot * (i + 0.5)
  const half = Math.min(22, slot * 0.34)
  const depth = half * 0.5
  const sideTop = TOP + depth
  const tubeHeight = BASE - sideTop
  const anyOver = days.some(isOver)

  return (
    <div>
      <svg
        viewBox={`0 0 ${VIEW.width} ${VIEW.height}`}
        role="group"
        aria-label="Thời gian dùng mỗi ngày so với quota của ngày đó"
        className="mx-auto block max-w-[560px] overflow-visible"
      >
        {days.map((d, i) => {
          const cx = centerOf(i)
          const isLast = highlightLast && i === days.length - 1
          const over = isOver(d)
          const ratio = d.quota > 0 ? d.minutes / d.quota : d.minutes > 0 ? 2 : 0
          const fillHeight = fillHeightOf(d, tubeHeight)
          const tube = prismFaces(cx, half, depth, sideTop, BASE)
          const fill = prismFaces(cx, half, depth, BASE - fillHeight, BASE)
          const color = over ? 'fill-danger-solid' : highlightLast && !isLast ? 'fill-blue-light' : 'fill-blue'
          const percent = d.quota > 0 ? `${over ? Math.ceil(ratio * 100) : Math.round(ratio * 100)}%` : over ? 'Vượt' : '—'
          const labelY = BASE + depth + 22
          return (
            <g key={d.label + i}>
              {/* Ống rỗng: hai mặt bên hơi xám để thấy khối, mặt trên sẽ vẽ sau cùng đè lên phần màu như nắp kính. */}
              <polygon points={tube.left} className="fill-canvas stroke-line" strokeLinejoin="round" />
              <polygon points={tube.right} className="fill-gray-soft stroke-line" strokeLinejoin="round" />

              {fillHeight > 0 && (
                <g className="animate-rise" style={{ animationDelay: `${i * 45}ms` }}>
                  <polygon points={fill.left} className={color} />
                  <polygon points={fill.right} className={color} />
                  <polygon points={fill.right} className="fill-ink" fillOpacity={0.16} />
                  <polygon points={fill.top} className={color} />
                  <polygon points={fill.top} className="fill-surface" fillOpacity={0.4} />
                </g>
              )}

              <polygon points={tube.top} className="fill-surface stroke-line" fillOpacity={0.5} strokeLinejoin="round" />

              <text
                x={cx}
                y={labelY}
                textAnchor="middle"
                className={cn('text-[13px] font-semibold tabular-nums', over ? 'fill-danger' : isLast ? 'fill-ink' : 'fill-muted')}
              >
                {percent}
              </text>
              <text x={cx} y={labelY + 16} textAnchor="middle" className={cn('text-xs', isLast ? 'fill-ink font-bold' : 'fill-muted')}>
                {d.label}
              </text>
              <text x={cx} y={labelY + 30} textAnchor="middle" className={cn('text-[11px]', isLast ? 'fill-ink font-bold' : 'fill-faint')}>
                {formatShortHours(d.minutes)}
              </text>
            </g>
          )
        })}

        {/* Lớp tương tác nằm trên cùng để rê chuột hay Tab tới đều hiện thông tin. */}
        {days.map((d, i) => {
          const fillTop = BASE - fillHeightOf(d, tubeHeight)
          return (
            <g
              key={d.label + i}
              role="img"
              tabIndex={0}
              aria-label={`${d.label}: ${formatShortHours(d.minutes)}. ${quotaNote(d.minutes, d.quota)}`}
              className="group/col outline-none"
            >
              <rect
                x={PAD + slot * i}
                y={0}
                width={slot}
                height={VIEW.height - 4}
                rx={8}
                className="fill-transparent transition-[fill] duration-150 group-hover/col:fill-primary/7 group-focus/col:fill-primary/7"
              />
              <Tip
                centerX={centerOf(i)}
                top={Math.max(TOP, fillTop - depth)}
                lines={[{ text: `${d.label} · ${formatShortHours(d.minutes)}`, strong: true }, { text: quotaNote(d.minutes, d.quota) }]}
              />
            </g>
          )
        })}
      </svg>

      <Legend>
        {highlightLast ? (
          <>
            <LegendItem swatch={<Swatch className="bg-blue-light" />}>Các ngày trước</LegendItem>
            <LegendItem swatch={<Swatch className="bg-blue" />}>Hôm nay</LegendItem>
          </>
        ) : (
          <LegendItem swatch={<Swatch className="bg-blue" />}>Thời gian dùng</LegendItem>
        )}
        {anyOver && <LegendItem swatch={<Swatch className="bg-danger-solid" />}>Vượt quota</LegendItem>}
        <LegendItem swatch={<Swatch className="border border-axis bg-canvas" />}>Cả ống = quota của ngày</LegendItem>
      </Legend>
    </div>
  )
}

/** Vượt quota: dùng nhiều hơn quota, hoặc quota là 0 mà vẫn có dùng. */
function isOver(d: Day): boolean {
  return d.minutes > d.quota
}

/** Chiều cao phần tô màu (px): vượt quota thì đầy ống, không dùng thì 0, còn lại theo tỉ lệ (tối thiểu MIN_FILL). */
function fillHeightOf(d: Day, tubeHeight: number): number {
  if (isOver(d)) return tubeHeight
  if (d.minutes <= 0) return 0
  return Math.max((d.minutes / d.quota) * tubeHeight, MIN_FILL)
}
