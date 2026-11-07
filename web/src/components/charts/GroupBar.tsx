import { REPORT_GROUPS } from '../../data/types.ts'
import type { ReportGroup } from '../../data/types.ts'
import { formatDuration } from '../../lib/time.ts'
import { Legend, LegendItem, Swatch } from './parts.tsx'

const GROUP_BG: Record<ReportGroup, string> = {
  'Trò chơi': 'bg-cat-game',
  'Học tập': 'bg-cat-study',
  'Giải trí': 'bg-cat-fun',
  Khác: 'bg-cat-other',
}

type Props = {
  byGroup: Record<ReportGroup, number>
  /** Chiều dài thanh tính theo số phút này. Nếu quota lớn hơn tổng đã dùng thì phần còn lại để xám. */
  total: number
}

/** Một thanh ngang xếp các nhóm ứng dụng nối nhau, kèm chú giải. Dùng cho đồng hồ ở khay và tab 7 ngày. */
export function GroupBar({ byGroup, total }: Props) {
  const scale = Math.max(total, REPORT_GROUPS.reduce((sum, g) => sum + byGroup[g], 0), 1)
  const summary = REPORT_GROUPS.map((g) => `${g} ${formatDuration(byGroup[g])}`).join(', ')
  return (
    <div>
      <div role="img" aria-label={summary} className="flex h-3.5 gap-0.5 overflow-hidden rounded-[7px] bg-gray-soft">
        {REPORT_GROUPS.filter((g) => byGroup[g] > 0).map((g, i) => (
          <div
            key={g}
            className={`animate-rise-x ${GROUP_BG[g]}`}
            style={{ width: `${(byGroup[g] / scale) * 100}%`, animationDelay: `${i * 60}ms` }}
          />
        ))}
      </div>
      <Legend>
        {REPORT_GROUPS.map((g) => (
          <LegendItem key={g} swatch={<Swatch className={GROUP_BG[g]} />}>
            {g} {formatDuration(byGroup[g])}
          </LegendItem>
        ))}
      </Legend>
    </div>
  )
}
