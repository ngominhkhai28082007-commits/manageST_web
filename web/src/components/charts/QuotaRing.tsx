import { cn } from '../../lib/cn.ts'
import { formatDuration, formatShortHours } from '../../lib/time.ts'
import { REPORT_GROUPS } from '../../data/types.ts'
import type { ReportGroup } from '../../data/types.ts'
import { Swatch } from './parts.tsx'

const RADIUS = 50
const CIRCUMFERENCE = 2 * Math.PI * RADIUS
/** Khe hở giữa hai đoạn cung liền nhau. */
const GAP = 3

const GROUP_STYLE: Record<ReportGroup, { stroke: string; swatch: string }> = {
  'Trò chơi': { stroke: 'stroke-cat-game', swatch: 'bg-cat-game' },
  'Học tập': { stroke: 'stroke-cat-study', swatch: 'bg-cat-study' },
  'Giải trí': { stroke: 'stroke-cat-fun', swatch: 'bg-cat-fun' },
  Khác: { stroke: 'stroke-cat-other', swatch: 'bg-cat-other' },
}

type Props = {
  /** Số phút đã dùng hôm nay theo từng nhóm ứng dụng. */
  byGroup: Record<ReportGroup, number>
  /** Quota của hôm nay (đã cộng phần được cho thêm). */
  quota: number
}

const compact = (minutes: number): string => (minutes < 60 ? `${minutes} phút` : formatShortHours(minutes))

/** Vòng tròn quota: mỗi nhóm ứng dụng là một đoạn cung, phần xám là thời gian còn lại. Dùng quá quota thì vòng đầy và ghi rõ. */
export function QuotaRing({ byGroup, quota }: Props) {
  const used = REPORT_GROUPS.reduce((total, g) => total + byGroup[g], 0)
  // Vòng luôn đủ chỗ cho cả phần đã dùng lẫn phần quota, nên dùng quá quota vẫn không bị tràn.
  const total = Math.max(quota, used)
  const remaining = Math.max(0, quota - used)
  const percent = quota > 0 ? Math.round((used / quota) * 100) : null

  // Mỗi đoạn cung bắt đầu ngay sau tổng các đoạn đứng trước nó.
  const active = REPORT_GROUPS.filter((g) => byGroup[g] > 0)
  const arcs = active.map((g, i) => {
    const before = active.slice(0, i).reduce((sum, h) => sum + byGroup[h], 0)
    const length = (byGroup[g] / total) * CIRCUMFERENCE
    return { group: g, dash: Math.max(length - GAP, 0.5), offset: (before / total) * CIRCUMFERENCE }
  })

  const summary = `${percent === null ? 'Chưa đặt quota' : `${percent}% quota đã dùng`}: ${REPORT_GROUPS.map((g) => `${g} ${byGroup[g]} phút`).join(', ')}`

  return (
    <div className="flex items-center gap-4">
      <svg viewBox="0 0 140 140" role="img" aria-label={summary} className="size-[140px] shrink-0">
        <g transform="rotate(-90 70 70)" fill="none" strokeWidth={15}>
          <circle cx={70} cy={70} r={RADIUS} className="stroke-line" />
          {arcs.map((arc, i) => (
            <circle
              key={arc.group}
              cx={70}
              cy={70}
              r={RADIUS}
              className={cn('animate-arc', GROUP_STYLE[arc.group].stroke)}
              strokeDasharray={`${arc.dash} ${CIRCUMFERENCE}`}
              strokeDashoffset={-arc.offset}
              style={{ animationDelay: `${i * 90}ms` }}
            />
          ))}
        </g>
        <text x={70} y={72} textAnchor="middle" className="fill-ink text-[26px] font-bold">
          {percent === null ? '—' : `${percent}%`}
        </text>
        <text x={70} y={90} textAnchor="middle" className="fill-muted text-xs">
          đã dùng
        </text>
      </svg>

      <ul className="flex min-w-0 flex-1 flex-col gap-2.5">
        {REPORT_GROUPS.map((g) => (
          <li key={g} className="flex items-center gap-2 text-[13px] text-muted">
            <Swatch className={GROUP_STYLE[g].swatch} />
            {g}
            <b className="ml-auto font-semibold text-ink">{formatDuration(byGroup[g])}</b>
          </li>
        ))}
        <li className="flex items-center gap-2 text-[13px] text-muted">
          <Swatch className="bg-line" />
          Còn lại
          <b className="ml-auto font-semibold text-ink">{remaining > 0 ? compact(remaining) : 'Hết giờ'}</b>
        </li>
      </ul>
    </div>
  )
}
