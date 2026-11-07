import { formatShortHours } from '../../lib/time.ts'
import { filledHeight, prismFaces, quotaNote, tubeLayout, usageShare } from './geometry.ts'
import { Legend, LegendItem, Swatch, TubeBack, TubeHit, TubeLabels, TubeLid, TubeSegment } from './parts.tsx'

type Day = { label: string; minutes: number; quota: number }

type Props = {
  days: Day[]
  /** Tô đậm ống cuối (hôm nay), các ống trước nhạt hơn. */
  highlightLast?: boolean
}

/**
 * Mỗi ngày là một ống khối: cả ống là quota của ngày đó (100%), phần tô màu là phần đã dùng, phần trăm ghi dưới ống.
 * Dùng vượt quota thì ống đầy, chuyển màu cảnh báo và số phần trăm lớn hơn 100%, để phần màu không bao giờ tràn ra ngoài ống.
 * Vẽ bằng SVG (ba mặt: trái, phải, trên) nên sắc nét ở mọi kích cỡ và dùng màu của ứng dụng.
 */
export function WeekBars({ days, highlightLast = true }: Props) {
  if (days.length === 0) return null
  const layout = tubeLayout(days.length)
  const anyOver = days.some((d) => usageShare(d.minutes, d.quota).over)

  return (
    <div>
      <svg
        viewBox={`0 0 ${layout.view.width} ${layout.view.height}`}
        role="group"
        aria-label="Thời gian dùng mỗi ngày so với quota của ngày đó"
        className="mx-auto block max-w-[560px] overflow-visible"
      >
        {days.map((d, i) => {
          const cx = layout.centerOf(i)
          const isLast = highlightLast && i === days.length - 1
          const share = usageShare(d.minutes, d.quota)
          const filled = filledHeight(d.minutes, d.quota, layout.height)
          const color = share.over ? 'fill-danger-solid' : highlightLast && !isLast ? 'fill-blue-light' : 'fill-blue'
          const tube = prismFaces(cx, layout.half, layout.depth, layout.sideTop, layout.base)
          return (
            <g key={d.label + i}>
              <TubeBack faces={tube} />
              {filled > 0 && (
                <g className="animate-rise" style={{ animationDelay: `${i * 45}ms` }}>
                  <TubeSegment faces={prismFaces(cx, layout.half, layout.depth, layout.base - filled, layout.base)} className={color} withTop />
                </g>
              )}
              <TubeLid faces={tube} />
              <TubeLabels
                cx={cx}
                y={layout.base + layout.depth + 22}
                percent={share.label}
                label={d.label}
                hours={formatShortHours(d.minutes)}
                over={share.over}
                emphasis={isLast}
              />
            </g>
          )
        })}

        {days.map((d, i) => (
          <TubeHit
            key={d.label + i}
            x={layout.left + layout.slot * i}
            width={layout.slot}
            height={layout.view.height - 4}
            centerX={layout.centerOf(i)}
            tipTop={Math.max(layout.top, layout.base - filledHeight(d.minutes, d.quota, layout.height) - layout.depth)}
            lines={[{ text: `${d.label} · ${formatShortHours(d.minutes)}`, strong: true }, { text: quotaNote(d.minutes, d.quota) }]}
          />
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
        {anyOver && <LegendItem swatch={<Swatch className="bg-danger-solid" />}>Vượt quota</LegendItem>}
        <LegendItem swatch={<Swatch className="border border-axis bg-canvas" />}>Cả ống = quota của ngày</LegendItem>
      </Legend>
    </div>
  )
}
