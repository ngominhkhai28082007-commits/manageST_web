import { formatShortHours } from '../../lib/time.ts'
import { REPORT_GROUPS } from '../../data/types.ts'
import type { ReportGroup } from '../../data/types.ts'
import { Donut } from './Donut.tsx'
import type { DonutPiece } from './Donut.tsx'
import { percentLabel } from './donut.ts'
import { GROUP_STYLE } from './stackedGroups.ts'

type Props = {
  byGroup: Record<ReportGroup, number>
  /** Khoảng thời gian ghi dưới tổng ở giữa vòng, vd "7 ngày qua". */
  caption: string
}

/** Vòng tròn tỉ lệ giữa các nhóm ứng dụng trong một khoảng thời gian (không có quota): phần trăm tính trên tổng đã dùng. */
export function GroupDonut({ byGroup, caption }: Props) {
  const total = REPORT_GROUPS.reduce((sum, g) => sum + byGroup[g], 0)
  const pieces: DonutPiece[] = REPORT_GROUPS.filter((g) => byGroup[g] > 0).map((g) => ({
    key: g,
    value: byGroup[g],
    label: percentLabel(byGroup[g], total),
    fill: GROUP_STYLE[g].fill,
    tint: GROUP_STYLE[g].tint,
    edge: GROUP_STYLE[g].edge,
  }))
  const summary = `Tỉ lệ theo nhóm trong ${caption}: ${REPORT_GROUPS.map((g) => `${g} ${percentLabel(byGroup[g], total)}`).join(', ')}`

  return <Donut pieces={pieces} aria-label={summary} center={{ big: total > 0 ? formatShortHours(total) : '—', small: caption, size: 26 }} />
}
