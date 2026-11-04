import { cn } from '../../lib/cn.ts'
import { formatShortHours } from '../../lib/time.ts'
import { CHART, columnPath, makeScale, quotaNote, slotsOf } from './geometry.ts'
import { Axes, Legend, LegendItem, QuotaSwatch, Swatch, Tip } from './parts.tsx'

type Day = { label: string; minutes: number; quota: number }

type Props = {
  days: Day[]
  /** Tô đậm cột cuối (hôm nay), các cột trước nhạt hơn. */
  highlightLast?: boolean
}

/** Cột thời gian dùng mỗi ngày kèm đường quota của ngày đó, cùng một trục giờ. */
export function WeekBars({ days, highlightLast = true }: Props) {
  if (days.length === 0) return null
  const scale = makeScale(Math.max(...days.flatMap((d) => [d.minutes, d.quota])))
  const { slot, centerOf } = slotsOf(days.length)
  const barWidth = Math.min(24, slot * 0.5)
  const quotaPoints = days.map((d, i) => `${centerOf(i)},${scale.y(d.quota)}`).join(' ')

  return (
    <div>
      <svg
        viewBox={`0 0 ${CHART.width} ${CHART.height}`}
        role="group"
        aria-label="Thời gian dùng mỗi ngày và quota của ngày đó"
        className="mx-auto block max-w-[560px] overflow-visible"
      >
        <Axes scale={scale} />

        {days.map((d, i) => {
          const cx = centerOf(i)
          const isLast = highlightLast && i === days.length - 1
          const top = scale.y(d.minutes)
          return (
            <path
              key={d.label + i}
              d={columnPath(cx - barWidth / 2, barWidth, top, CHART.base)}
              className={cn('animate-rise', highlightLast && !isLast ? 'fill-blue-light' : 'fill-blue')}
              style={{ animationDelay: `${i * 45}ms` }}
            />
          )
        })}

        <polyline
          points={quotaPoints}
          className="animate-rise-x fill-none stroke-ink"
          strokeWidth={2}
          strokeLinecap="round"
          strokeLinejoin="round"
          style={{ animationDelay: '250ms' }}
        />
        <g className="animate-fade-in fill-ink stroke-surface" strokeWidth={2} style={{ animationDelay: '650ms' }}>
          {days.map((d, i) => (
            <circle key={d.label + i} cx={centerOf(i)} cy={scale.y(d.quota)} r={4} />
          ))}
        </g>

        {days.map((d, i) => {
          const cx = centerOf(i)
          const isLast = highlightLast && i === days.length - 1
          return (
            <g key={d.label + i}>
              <text x={cx} y={244} textAnchor="middle" className={cn('text-xs', isLast ? 'fill-ink font-bold' : 'fill-muted')}>
                {d.label}
              </text>
              <text x={cx} y={260} textAnchor="middle" className={cn('text-[11px]', isLast ? 'fill-ink font-bold' : 'fill-faint')}>
                {formatShortHours(d.minutes)}
              </text>
            </g>
          )
        })}

        {/* Lớp tương tác nằm trên cùng để rê chuột hay Tab tới đều hiện thông tin. */}
        {days.map((d, i) => (
          <g
            key={d.label + i}
            role="img"
            tabIndex={0}
            aria-label={`${d.label}: ${formatShortHours(d.minutes)}. ${quotaNote(d.minutes, d.quota)}`}
            className="group/col outline-none"
          >
            <rect
              x={CHART.left + slot * i}
              y={0}
              width={slot}
              height={CHART.height - 4}
              rx={8}
              className="fill-transparent transition-[fill] duration-150 group-hover/col:fill-primary/7 group-focus/col:fill-primary/7"
            />
            <Tip
              centerX={centerOf(i)}
              top={Math.min(scale.y(d.minutes), scale.y(d.quota))}
              lines={[{ text: `${d.label} · ${formatShortHours(d.minutes)}`, strong: true }, { text: quotaNote(d.minutes, d.quota) }]}
            />
          </g>
        ))}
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
        <LegendItem swatch={<QuotaSwatch />}>Quota của ngày</LegendItem>
      </Legend>
    </div>
  )
}
