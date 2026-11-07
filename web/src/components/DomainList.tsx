import { formatDuration } from '../lib/time.ts'
import type { TopDomain } from '../data/selectors.ts'
import { ProgressBar } from './ui/ProgressBar.tsx'

/** Tên miền đã vào, kèm thanh tỉ lệ. Chỉ có tên miền, không có nội dung trang (dữ liệu tối thiểu theo Quy định 4). */
export function DomainList({ domains }: { domains: TopDomain[] }) {
  const peak = domains[0]?.minutes ?? 0
  return (
    <ul className="flex flex-col">
      {domains.map((d, i) => (
        <li key={d.domain} className="flex items-center gap-3 border-t border-line py-2.5 first:border-t-0">
          <span className="w-[172px] shrink-0 truncate text-sm" title={d.domain}>
            {d.domain}
          </span>
          <ProgressBar className="flex-1" label={`${d.domain}: ${formatDuration(d.minutes)}`} value={d.minutes} max={peak} delayMs={i * 60} />
          <span className="w-24 shrink-0 text-right text-[13px] font-semibold tabular-nums">{formatDuration(d.minutes)}</span>
        </li>
      ))}
    </ul>
  )
}
