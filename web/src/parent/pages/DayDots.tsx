import { DAY_KEYS, DAY_NAMES } from '../../lib/time.ts'
import type { DayKey } from '../../lib/time.ts'
import { cn } from '../../lib/cn.ts'

/** Bảy chấm tròn T2..CN chỉ để xem: ngày nào có hiệu lực thì tô màu. */
export function DayDots({ days, tone }: { days: DayKey[]; tone: 'lock' | 'study' }) {
  return (
    <ul className="flex gap-1.5" aria-label={`Áp dụng vào: ${days.map((d) => DAY_NAMES[d]).join(', ') || 'không ngày nào'}`}>
      {DAY_KEYS.map((d) => {
        const on = days.includes(d)
        return (
          <li
            key={d}
            aria-hidden
            className={cn(
              'grid size-[34px] place-items-center rounded-full border text-xs',
              on ? (tone === 'lock' ? 'border-primary bg-primary font-semibold text-white' : 'border-accent bg-accent font-semibold text-white') : 'border-axis bg-surface text-faint',
            )}
          >
            {d}
          </li>
        )
      })}
    </ul>
  )
}

/** Bảy nút chọn ngày. Mỗi nút là một công tắc bật/tắt, đọc được bằng trình đọc màn hình. */
export function DayPicker({ value, onChange }: { value: DayKey[]; onChange: (days: DayKey[]) => void }) {
  const toggle = (d: DayKey) => onChange(DAY_KEYS.filter((k) => (k === d ? !value.includes(k) : value.includes(k))))
  return (
    <div className="flex gap-1.5">
      {DAY_KEYS.map((d) => {
        const on = value.includes(d)
        return (
          <button
            key={d}
            type="button"
            aria-pressed={on}
            aria-label={DAY_NAMES[d]}
            onClick={() => toggle(d)}
            className={cn(
              'grid size-10 place-items-center rounded-full border text-[13px] transition-[background-color,border-color,color,transform] duration-150 ease-out-strong active:scale-95',
              on ? 'border-primary bg-primary font-semibold text-white' : 'border-axis bg-surface text-muted hover:bg-primary-soft',
            )}
          >
            {d}
          </button>
        )
      })}
    </div>
  )
}
