import { useRef } from 'react'
import type { KeyboardEvent, ReactNode } from 'react'
import type { LucideIcon } from 'lucide-react'
import { cn } from '../../lib/cn.ts'

type Option<T> = { value: T; label: ReactNode; icon?: LucideIcon }

type Props<T extends string | number> = {
  options: Option<T>[]
  value: T
  onChange: (value: T) => void
  'aria-label': string
  /** segmented: các nút dính liền (7 ngày / 30 ngày). pills: viên thuốc rời, tự xuống dòng (chọn số phút, lý do). */
  variant?: 'segmented' | 'pills'
}

/** Nhóm lựa chọn một trong nhiều. Dùng phím mũi tên để chuyển như nhóm radio. */
export function Segmented<T extends string | number>({
  options,
  value,
  onChange,
  'aria-label': label,
  variant = 'segmented',
}: Props<T>) {
  const buttons = useRef<(HTMLButtonElement | null)[]>([])
  const pills = variant === 'pills'

  const onKeyDown = (e: KeyboardEvent, index: number) => {
    const step = e.key === 'ArrowRight' || e.key === 'ArrowDown' ? 1 : e.key === 'ArrowLeft' || e.key === 'ArrowUp' ? -1 : 0
    if (step === 0) return
    e.preventDefault()
    const next = (index + step + options.length) % options.length
    onChange(options[next]!.value)
    buttons.current[next]?.focus()
  }

  return (
    <div
      role="radiogroup"
      aria-label={label}
      className={pills ? 'flex flex-wrap gap-2.5' : 'inline-flex gap-0.5 rounded-xl bg-gray-soft p-1'}
    >
      {options.map((option, i) => {
        const selected = option.value === value
        const Icon = option.icon
        return (
          <button
            key={option.value}
            ref={(el) => {
              buttons.current[i] = el
            }}
            type="button"
            role="radio"
            aria-checked={selected}
            tabIndex={selected ? 0 : -1}
            onClick={() => onChange(option.value)}
            onKeyDown={(e) => onKeyDown(e, i)}
            className={cn(
              'inline-flex items-center gap-2 transition-[background-color,border-color,color,transform] duration-150 ease-out-strong active:scale-[0.97]',
              pills ? 'h-11 rounded-full border px-4 text-sm' : 'h-9 rounded-[9px] px-4 text-[13px]',
              selected && 'border-primary bg-primary font-semibold text-white',
              !selected && pills && 'border-axis bg-surface text-ink hover:bg-primary-soft',
              !selected && !pills && 'text-muted hover:bg-surface',
            )}
          >
            {Icon && <Icon className="size-[18px]" aria-hidden />}
            {option.label}
          </button>
        )
      })}
    </div>
  )
}
