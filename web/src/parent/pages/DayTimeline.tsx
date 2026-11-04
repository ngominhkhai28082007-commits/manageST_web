import { dayRuns } from '../../data/schedule.ts'
import type { RunKind } from '../../data/schedule.ts'
import type { Schedule } from '../../data/types.ts'
import { formatClock } from '../../lib/time.ts'
import type { DayKey } from '../../lib/time.ts'
import { cn } from '../../lib/cn.ts'

const MINUTES = 1440
const SEGMENT_STYLE: Record<RunKind, string> = {
  free: 'bg-accent-soft text-accent',
  lock: 'bg-primary text-white',
  study: 'bg-yellow-bright text-yellow-ink',
}

const hourLabel = (minute: number): string => `${Math.floor(minute / 60)}h`

/** Thanh 24 giờ cho một ngày, vẽ từ bản nháp đang sửa nên đổi khung giờ là thấy ngay. Vạch đen là "bây giờ". */
export function DayTimeline({ schedules, day, now }: { schedules: Schedule[]; day: DayKey; now: string }) {
  const runs = dayRuns(schedules, day)
  const nowMinute = Number(formatClock(now).slice(0, 2)) * 60 + Number(formatClock(now).slice(3))
  const summary = runs.map((r) => `${r.label} ${hourLabel(r.start)} đến ${r.end === MINUTES ? '24h' : hourLabel(r.end)}`).join(', ')
  // Chỉ ghi giờ ở các điểm đổi đoạn (và hai đầu), để nhãn không chồng lên nhau.
  const marks = [0, ...runs.slice(1).map((r) => r.start), MINUTES].reduce<number[]>((kept, m) => {
    const last = kept.at(-1)
    return last === undefined || (m - last) / MINUTES >= 0.04 ? [...kept, m] : kept
  }, [])

  return (
    <div>
      <div className="relative">
        <div role="img" aria-label={`Một ngày 24 giờ: ${summary}`} className="flex h-11 gap-0.5">
          {runs.map((r, i) => (
            <div
              key={`${r.start}-${r.kind}`}
              className={cn(
                'grid animate-rise-x place-items-center overflow-hidden rounded text-[13px] font-semibold whitespace-nowrap',
                SEGMENT_STYLE[r.kind],
                i === 0 && 'rounded-l-[10px]',
                i === runs.length - 1 && 'rounded-r-[10px]',
              )}
              style={{ width: `${((r.end - r.start) / MINUTES) * 100}%`, animationDelay: `${i * 60}ms` }}
            >
              {(r.end - r.start) / MINUTES > 0.07 ? r.label : ''}
            </div>
          ))}
        </div>
        <div
          aria-hidden
          className="absolute -top-[26px] -bottom-1 w-0 border-l-2 border-ink"
          style={{ left: `${(nowMinute / MINUTES) * 100}%` }}
        >
          <span className="absolute -top-0.5 left-1/2 -translate-x-1/2 rounded-md bg-ink px-2 py-0.5 text-xs font-semibold whitespace-nowrap text-white">
            Bây giờ {formatClock(now)}
          </span>
        </div>
      </div>
      <div className="relative mt-2 h-5 text-xs text-faint" aria-hidden>
        {marks.map((m, i) => (
          <span
            key={`${m}-${i}`}
            className="absolute"
            style={{ left: `${(m / MINUTES) * 100}%`, transform: m === 0 ? undefined : m === MINUTES ? 'translateX(-100%)' : 'translateX(-50%)' }}
          >
            {m === MINUTES ? '24h' : hourLabel(m)}
          </span>
        ))}
      </div>
    </div>
  )
}
