import { formatDuration, formatShortHours } from '../../lib/time.ts'
import { REPORT_GROUPS } from '../../data/types.ts'
import { filledHeight, prismFaces, quotaNote, tubeLayout, usageShare } from './geometry.ts'
import { Legend, LegendItem, Swatch, TubeBack, TubeHit, TubeLabels, TubeLid, TubeSegment } from './parts.tsx'
import type { TipLine } from './parts.tsx'
import { GROUP_STYLE, totalOf } from './stackedGroups.ts'
import type { StackedDay } from './stackedGroups.ts'

/**
 * Ống khối xếp chồng theo nhóm ứng dụng (dùng cho 7 và 30 ngày): cả ống là quota của ngày, các đoạn màu cộng lại là phần đã dùng.
 * Mỗi đoạn cao đúng bằng số phút của nhóm đó nhân cùng một tỉ lệ (chiều cao ống chia quota), nên các đoạn luôn khớp phần đã dùng.
 * Vượt quota thì ống đầy và các đoạn chia theo tỉ lệ của chúng trong tổng đã dùng; nắp ống viền đỏ và phần trăm màu đỏ.
 */
export function StackedTubes({ days }: { days: StackedDay[] }) {
  if (days.length === 0) return null
  const layout = tubeLayout(days.length)
  const anyOver = days.some((d) => usageShare(totalOf(d), d.quota).over)

  return (
    <div>
      <svg
        viewBox={`0 0 ${layout.view.width} ${layout.view.height}`}
        role="group"
        aria-label="Thời gian dùng mỗi ngày theo nhóm ứng dụng so với quota của ngày đó"
        className="mx-auto block max-w-[560px] overflow-visible"
      >
        {days.map((d, i) => {
          const cx = layout.centerOf(i)
          const total = totalOf(d)
          const share = usageShare(total, d.quota)
          const filled = filledHeight(total, d.quota, layout.height)
          const perMinute = total > 0 ? filled / total : 0
          const groups = REPORT_GROUPS.filter((g) => d.byGroup[g] > 0)
          const tube = prismFaces(cx, layout.half, layout.depth, layout.sideTop, layout.base)
          return (
            <g key={d.label + i}>
              <TubeBack faces={tube} />
              <g className="animate-rise" style={{ animationDelay: `${i * 45}ms` }}>
                {groups.map((g, k) => {
                  // Đoạn k nằm trên các đoạn 0..k-1: đáy của nó là tổng các đoạn bên dưới, đỉnh là tổng tới hết đoạn k.
                  const below = groups.slice(0, k).reduce((sum, h) => sum + d.byGroup[h], 0)
                  const faces = prismFaces(cx, layout.half, layout.depth, layout.base - (below + d.byGroup[g]) * perMinute, layout.base - below * perMinute)
                  return <TubeSegment key={g} faces={faces} className={GROUP_STYLE[g].fill} withTop={k === groups.length - 1} seam />
                })}
              </g>
              <TubeLid faces={tube} over={share.over} />
              {layout.hasLabel(i) && (
                <TubeLabels
                  cx={cx}
                  y={layout.base + layout.depth + 22}
                  percent={share.label}
                  label={d.label}
                  hours={formatShortHours(total)}
                  over={share.over}
                  emphasis={i === days.length - 1}
                  dateOnly={layout.sparse}
                />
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
            <TubeHit
              key={d.label + i}
              x={layout.left + layout.slot * i}
              width={layout.slot}
              height={layout.view.height - 4}
              centerX={layout.centerOf(i)}
              tipTop={Math.max(layout.top, layout.base - filledHeight(total, d.quota, layout.height) - layout.depth)}
              lines={lines}
            />
          )
        })}
      </svg>

      <Legend>
        {REPORT_GROUPS.map((g) => (
          <LegendItem key={g} swatch={<Swatch className={GROUP_STYLE[g].swatch} />}>
            {g}
          </LegendItem>
        ))}
        {anyOver && <LegendItem swatch={<Swatch className="border-2 border-danger-solid bg-surface" />}>Vượt quota</LegendItem>}
        <LegendItem swatch={<Swatch className="border border-axis bg-canvas" />}>Cả ống = quota của ngày</LegendItem>
      </Legend>
    </div>
  )
}
