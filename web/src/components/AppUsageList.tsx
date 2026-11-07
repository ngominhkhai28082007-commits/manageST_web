import { cn } from '../lib/cn.ts'
import { groupStyleOf } from '../lib/appGroup.ts'
import { formatDuration } from '../lib/time.ts'
import type { AppEntry } from '../data/types.ts'
import type { TopApp } from '../data/selectors.ts'
import { ProgressBar } from './ui/ProgressBar.tsx'

type Props = {
  apps: TopApp[]
  /** Danh sách ứng dụng trong chính sách, để biết mỗi ứng dụng thuộc nhóm nào (quyết định màu và icon). */
  entries: AppEntry[]
}

/** Danh sách ứng dụng dùng nhiều nhất: số thứ tự, icon theo nhóm, thanh tỉ lệ so với ứng dụng đứng đầu. */
export function AppUsageList({ apps, entries }: Props) {
  const peak = apps[0]?.minutes ?? 0
  return (
    <ol className="flex flex-col">
      {apps.map((app, i) => {
        const style = groupStyleOf(entries.find((a) => a.id === app.appId)?.group)
        return (
          <li key={app.appId} className="flex items-center gap-2.5 py-2">
            <span className="w-4 shrink-0 text-[13px] text-faint tabular-nums">{i + 1}</span>
            <span className={cn('grid size-9 shrink-0 place-items-center rounded-control', style.tile)}>
              <style.icon className="size-[18px]" aria-hidden />
            </span>
            <span className="w-[118px] shrink-0 truncate text-sm font-medium" title={app.name}>
              {app.name}
            </span>
            <ProgressBar
              className="flex-1"
              label={`${app.name}: ${formatDuration(app.minutes)}`}
              value={app.minutes}
              max={peak}
              tone={style.tone}
              delayMs={i * 60}
            />
            <span className="w-24 shrink-0 text-right text-[13px] font-semibold tabular-nums">
              {formatDuration(app.minutes)}
            </span>
          </li>
        )
      })}
    </ol>
  )
}
