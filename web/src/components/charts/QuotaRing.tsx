import { formatShortHours } from '../../lib/time.ts'
import { REPORT_GROUPS } from '../../data/types.ts'
import type { ReportGroup } from '../../data/types.ts'
import { Donut } from './Donut.tsx'
import type { DonutPiece } from './Donut.tsx'
import { percentLabel } from './donut.ts'
import { Swatch } from './parts.tsx'
import { GROUP_STYLE } from './stackedGroups.ts'

type Props = {
  /** Số phút đã dùng hôm nay theo từng nhóm ứng dụng. */
  byGroup: Record<ReportGroup, number>
  /** Quota của hôm nay (đã cộng phần được cho thêm). */
  quota: number
  /** false: chỉ vẽ vòng, bỏ danh sách chú giải bên dưới (dùng cho hình minh họa nhỏ). */
  legend?: boolean
}

const compact = (minutes: number): string => (minutes < 60 ? `${minutes} phút` : formatShortHours(minutes))

/**
 * Vòng tròn quota: mỗi nhóm ứng dụng là một đoạn có viên thuốc ghi phần trăm so với quota; phần sọc là thời gian còn lại.
 * Dùng quá quota thì vòng đầy (các đoạn chia theo tỉ lệ của chúng trong phần đã dùng), số ở giữa đỏ và ghi "vượt quota".
 */
export function QuotaRing({ byGroup, quota, legend = true }: Props) {
  const used = REPORT_GROUPS.reduce((total, g) => total + byGroup[g], 0)
  const remaining = Math.max(0, quota - used)
  const percent = quota > 0 ? Math.round((used / quota) * 100) : null
  const over = used > quota
  // Chưa đặt quota thì phần trăm tính trên phần đã dùng, để viên thuốc vẫn có nghĩa.
  const base = quota > 0 ? quota : used

  const pieces: DonutPiece[] = [
    ...REPORT_GROUPS.filter((g) => byGroup[g] > 0).map((g) => ({
      key: g,
      value: byGroup[g],
      label: percentLabel(byGroup[g], base),
      fill: GROUP_STYLE[g].fill,
      tint: GROUP_STYLE[g].tint,
      edge: GROUP_STYLE[g].edge,
    })),
    ...(remaining > 0 ? [{ key: 'rest', value: remaining, label: percentLabel(remaining, base), tint: 'fill-gray-soft', edge: 'stroke-axis', hatched: true }] : []),
  ]

  const summary = `${percent === null ? 'Chưa đặt quota' : `${percent}% quota đã dùng`}: ${REPORT_GROUPS.map((g) => `${g} ${byGroup[g]} phút`).join(', ')}`

  return (
    <div>
      <Donut
        pieces={pieces}
        aria-label={summary}
        center={{
          big: percent === null ? '—' : `${percent}%`,
          small: percent === null ? 'chưa đặt quota' : over ? 'vượt quota' : 'đã dùng',
          over: percent !== null && over,
        }}
      />

      {legend && (
        <ul className="mt-2 grid grid-cols-2 gap-x-5 gap-y-2.5">
          {REPORT_GROUPS.map((g) => (
            <li key={g} className="flex items-center gap-2 text-[13px] text-muted">
              <Swatch className={GROUP_STYLE[g].swatch} />
              {g}
              <b className="ml-auto font-semibold text-ink">{compact(byGroup[g])}</b>
            </li>
          ))}
          <li className="flex items-center gap-2 text-[13px] text-muted">
            <i
              aria-hidden
              className="size-3 shrink-0 rounded-[3px] border border-axis [background:repeating-linear-gradient(135deg,var(--color-axis)_0_2px,var(--color-canvas)_2px_4px)]"
            />
            Còn lại
            <b className="ml-auto font-semibold text-ink">{remaining > 0 ? compact(remaining) : 'Hết giờ'}</b>
          </li>
        </ul>
      )}
    </div>
  )
}
