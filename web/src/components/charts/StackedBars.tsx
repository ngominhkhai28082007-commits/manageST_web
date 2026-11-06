import { formatDuration, formatShortHours } from '../../lib/time.ts'
import { REPORT_GROUPS } from '../../data/types.ts'
import { cn } from '../../lib/cn.ts'
import { CHART, columnPath, makeScale, quotaNote, slotsOf } from './geometry.ts'
import { Axes, Legend, LegendItem, QuotaSwatch, Swatch, Tip } from './parts.tsx'
import type { TipLine } from './parts.tsx'
import { GROUP_STYLE, totalOf } from './stackedGroups.ts'
import type { StackedDay } from './stackedGroups.ts'
import { StackedTubes } from './StackedTubes.tsx'

/** Khe hở giữa hai đoạn xếp chồng, tính bằng px. */
const SEGMENT_GAP = 2

/** Từ chừng này ngày trở lên thì ống 3D quá chật, chuyển sang cột phẳng (nhãn thưa, không chấm). */
const TUBE_MAX_DAYS = 14

/**
 * Biểu đồ thời gian dùng theo ngày và nhóm ứng dụng. Ít ngày (7 ngày) vẽ ống khối xếp chồng, cả ống là quota;
 * nhiều ngày (30 ngày) vẽ cột phẳng xếp chồng kèm đường quota.
 */
export function StackedBars({ days }: { days: StackedDay[] }) {
  if (days.length === 0) return null
  return days.length <= TUBE_MAX_DAYS ? <StackedTubes days={days} /> : <FlatStackedBars days={days} />
}

/** Cột phẳng xếp chồng theo nhóm ứng dụng kèm đường quota, cho khoảng thời gian dài: nhãn thưa, không chấm quota. */
function FlatStackedBars({ days }: { days: StackedDay[] }) {
  const scale = makeScale(Math.max(...days.flatMap((d) => [totalOf(d), d.quota])))
  const { slot, centerOf } = slotsOf(days.length)
  const barWidth = Math.min(24, slot * 0.6)
  const quotaPoints = days.map((d, i) => `${centerOf(i)},${scale.y(d.quota)}`).join(' ')

  return (
    <div>
      <svg
        viewBox={`0 0 ${CHART.width} ${CHART.height}`}
        role="group"
        aria-label="Thời gian dùng mỗi ngày theo nhóm ứng dụng và quota"
        className="mx-auto block max-w-[560px] overflow-visible"
      >
        <Axes scale={scale} />

        {days.map((d, i) => {
          const x = centerOf(i) - barWidth / 2
          const groups = REPORT_GROUPS.filter((g) => d.byGroup[g] > 0)
          return (
            <g key={d.label + i} className="animate-rise" style={{ animationDelay: `${i * 12}ms` }}>
              {groups.map((g, k) => {
                const from = groups.slice(0, k).reduce((sum, h) => sum + d.byGroup[h], 0)
                const top = scale.y(from + d.byGroup[g])
                // Đoạn nào nằm trên một đoạn khác thì chừa khe 2px; chỉ đoạn trên cùng được bo góc.
                const bottom = scale.y(from) - (from > 0 ? SEGMENT_GAP : 0)
                return (
                  <path key={g} d={columnPath(x, barWidth, top, bottom, k === groups.length - 1)} className={GROUP_STYLE[g].fill} />
                )
              })}
            </g>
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

        {days.map((d, i) => {
          const isLast = i === days.length - 1
          const showLabel = i % 5 === 0 || isLast
          return (
            <g key={d.label + i}>
              {showLabel && (
                <text
                  x={centerOf(i)}
                  y={244}
                  textAnchor="middle"
                  className={cn('text-xs', isLast ? 'fill-ink font-bold' : 'fill-muted')}
                >
                  {d.label}
                </text>
              )}
            </g>
          )
        })}

        {days.map((d, i) => {
          const total = totalOf(d)
          const lines: TipLine[] = [
            { text: `${d.label} · ${formatShortHours(total)}`, strong: true },
            ...REPORT_GROUPS.filter((g) => d.byGroup[g] > 0).map((g) => ({ text: `${g}: ${formatDuration(d.byGroup[g])}` })),
            { text: quotaNote(total, d.quota) },
          ]
          return (
            <g
              key={d.label + i}
              role="img"
              tabIndex={0}
              aria-label={lines.map((l) => l.text).join('. ')}
              className="group/col outline-none"
            >
              <rect
                x={CHART.left + slot * i}
                y={0}
                width={slot}
                height={CHART.height - 4}
                rx={slot > 20 ? 8 : 3}
                className="fill-transparent transition-[fill] duration-150 group-hover/col:fill-primary/7 group-focus/col:fill-primary/7"
              />
              <Tip centerX={centerOf(i)} top={Math.min(scale.y(total), scale.y(d.quota))} lines={lines} />
            </g>
          )
        })}
      </svg>

      <Legend>
        {REPORT_GROUPS.map((g) => (
          <LegendItem key={g} swatch={<Swatch className={GROUP_STYLE[g].swatch} />}>
            {g}
          </LegendItem>
        ))}
        <LegendItem swatch={<QuotaSwatch />}>Quota của ngày</LegendItem>
      </Legend>
    </div>
  )
}
