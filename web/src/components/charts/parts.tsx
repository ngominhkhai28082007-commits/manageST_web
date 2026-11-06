import type { ReactNode } from 'react'
import { cn } from '../../lib/cn.ts'
import { CHART } from './geometry.ts'
import type { Scale } from './geometry.ts'

/** Các vạch kẻ ngang và nhãn giờ ở bên trái. Vạch 0 đậm hơn để làm đáy. */
export function Axes({ scale }: { scale: Scale }) {
  return (
    <g>
      {scale.ticks.map((minutes) => {
        const y = scale.y(minutes)
        return (
          <g key={minutes}>
            <line x1={CHART.left} x2={CHART.right} y1={y} y2={y} className={minutes === 0 ? 'stroke-axis' : 'stroke-grid'} />
            <text x={CHART.left - 8} y={y + 4} textAnchor="end" className="fill-faint text-[11px]">
              {minutes / 60}g
            </text>
          </g>
        )
      })}
    </g>
  )
}

export type TipLine = { text: string; strong?: boolean }

/**
 * Khung thông tin hiện khi rê chuột hoặc Tab tới một cột.
 * Phải đặt trong thẻ <g> có class `group/col`; khung tự nằm trên đỉnh cột và không tràn ra ngoài biểu đồ.
 */
export function Tip({ centerX, top, lines }: { centerX: number; top: number; lines: TipLine[] }) {
  const width = Math.max(...lines.map((l) => l.text.length)) * 7.2 + 22
  const height = 14 + lines.length * 18
  const x = Math.min(Math.max(centerX - width / 2, 0), CHART.width - width)
  const y = Math.max(-26, top - height - 8)
  return (
    <g
      transform={`translate(${x} ${y})`}
      className="pointer-events-none opacity-0 transition-opacity duration-150 ease-out group-hover/col:opacity-100 group-focus/col:opacity-100"
    >
      <rect width={width} height={height} rx={8} className="fill-ink" />
      {lines.map((line, i) => (
        <text
          key={line.text}
          x={10}
          y={20 + i * 18}
          className={cn(line.strong ? 'fill-white text-[13px] font-bold' : 'fill-blue-soft text-xs')}
        >
          {line.text}
        </text>
      ))}
    </g>
  )
}

export function Legend({ children }: { children: ReactNode }) {
  return <ul className="mt-3 flex flex-wrap gap-x-4.5 gap-y-2 text-xs text-muted">{children}</ul>
}

export function LegendItem({ swatch, children }: { swatch: ReactNode; children: ReactNode }) {
  return (
    <li className="inline-flex items-center gap-2">
      {swatch}
      {children}
    </li>
  )
}

export const Swatch = ({ className }: { className: string }) => (
  <i aria-hidden className={cn('size-3 shrink-0 rounded-[3px]', className)} />
)

/** Mẫu đường quota trong chú giải: một gạch ngang có chấm tròn ở giữa, giống đường vẽ trên biểu đồ. */
export const QuotaSwatch = () => (
  <svg width="24" height="12" viewBox="0 0 24 12" aria-hidden>
    <line x1="0" x2="24" y1="6" y2="6" className="stroke-ink" strokeWidth="2" />
    <circle cx="12" cy="6" r="4" className="fill-ink stroke-surface" strokeWidth="2" />
  </svg>
)

// ---- Các mảnh dùng chung cho biểu đồ ống khối (WeekBars, StackedTubes) -----------------------------------------------

type Faces = { left: string; right: string; top: string }

/** Hai mặt bên của ống rỗng, hơi xám để thấy khối. */
export function TubeBack({ faces }: { faces: Faces }) {
  return (
    <>
      <polygon points={faces.left} className="fill-canvas stroke-line" strokeLinejoin="round" />
      <polygon points={faces.right} className="fill-gray-soft stroke-line" strokeLinejoin="round" />
    </>
  )
}

/** Nắp kính của ống, vẽ sau cùng đè lên phần màu. Vượt quota thì viền đỏ đậm. */
export function TubeLid({ faces, over = false }: { faces: Faces; over?: boolean }) {
  return (
    <polygon
      points={faces.top}
      className={cn('fill-surface', over ? 'stroke-danger-solid' : 'stroke-line')}
      fillOpacity={0.5}
      strokeWidth={over ? 2 : 1}
      strokeLinejoin="round"
    />
  )
}

/**
 * Một đoạn màu trong ống: mặt trái, mặt phải (phủ thêm lớp tối cho có khối) và, nếu là đoạn trên cùng, mặt trên (phủ lớp sáng).
 * `seam`: viền trắng mảnh quanh đoạn, để các đoạn xếp chồng nhìn tách nhau.
 */
export function TubeSegment({ faces, className, withTop, seam = false }: { faces: Faces; className: string; withTop: boolean; seam?: boolean }) {
  const edge = seam ? { className: cn(className, 'stroke-surface'), strokeOpacity: 0.55, strokeLinejoin: 'round' as const } : { className }
  return (
    <>
      <polygon points={faces.left} {...edge} />
      <polygon points={faces.right} {...edge} />
      <polygon points={faces.right} className="fill-ink" fillOpacity={0.16} />
      {withTop && (
        <>
          <polygon points={faces.top} {...edge} />
          <polygon points={faces.top} className="fill-surface" fillOpacity={0.4} />
        </>
      )}
    </>
  )
}

/** Ba dòng nhãn dưới đáy ống: phần trăm, tên ngày, số giờ. Hôm nay đậm hơn; vượt quota thì phần trăm màu đỏ. */
export function TubeLabels({
  cx,
  y,
  percent,
  label,
  hours,
  over,
  emphasis,
}: {
  cx: number
  y: number
  percent: string
  label: string
  hours: string
  over: boolean
  emphasis: boolean
}) {
  return (
    <>
      <text
        x={cx}
        y={y}
        textAnchor="middle"
        className={cn('text-[13px] font-semibold tabular-nums', over ? 'fill-danger' : emphasis ? 'fill-ink' : 'fill-muted')}
      >
        {percent}
      </text>
      <text x={cx} y={y + 16} textAnchor="middle" className={cn('text-xs', emphasis ? 'fill-ink font-bold' : 'fill-muted')}>
        {label}
      </text>
      <text x={cx} y={y + 30} textAnchor="middle" className={cn('text-[11px]', emphasis ? 'fill-ink font-bold' : 'fill-faint')}>
        {hours}
      </text>
    </>
  )
}

/** Lớp tương tác của một ống: rê chuột hoặc Tab tới thì tô nền ô và hiện khung thông tin. Nằm trên cùng của biểu đồ. */
export function TubeHit({
  x,
  width,
  height,
  centerX,
  tipTop,
  lines,
}: {
  x: number
  width: number
  height: number
  centerX: number
  tipTop: number
  lines: TipLine[]
}) {
  return (
    <g role="img" tabIndex={0} aria-label={lines.map((l) => l.text).join('. ')} className="group/col outline-none">
      <rect
        x={x}
        y={0}
        width={width}
        height={height}
        rx={8}
        className="fill-transparent transition-[fill] duration-150 group-hover/col:fill-primary/7 group-focus/col:fill-primary/7"
      />
      <Tip centerX={centerX} top={tipTop} lines={lines} />
    </g>
  )
}
