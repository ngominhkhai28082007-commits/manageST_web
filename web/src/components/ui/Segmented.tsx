import { useRef } from 'react'
import type { KeyboardEvent, ReactNode } from 'react'
import { cn } from '../../lib/cn.ts'

type Props<T extends string | number> = {
  options: { value: T; label: ReactNode }[]
  value: T
  onChange: (value: T) => void
  'aria-label': string
}

/** Nhóm lựa chọn một trong nhiều (7 ngày / 30 ngày...). Dùng phím mũi tên để chuyển như nhóm radio. */
export function Segmented<T extends string | number>({ options, value, onChange, 'aria-label': label }: Props<T>) {
  const buttons = useRef<(HTMLButtonElement | null)[]>([])

  const onKeyDown = (e: KeyboardEvent, index: number) => {
    const step = e.key === 'ArrowRight' || e.key === 'ArrowDown' ? 1 : e.key === 'ArrowLeft' || e.key === 'ArrowUp' ? -1 : 0
    if (step === 0) return
    e.preventDefault()
    const next = (index + step + options.length) % options.length
    onChange(options[next]!.value)
    buttons.current[next]?.focus()
  }

  return (
    <div role="radiogroup" aria-label={label} className="inline-flex gap-0.5 rounded-xl bg-gray-soft p-1">
      {options.map((option, i) => {
        const selected = option.value === value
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
              'inline-flex h-9 items-center rounded-[9px] px-4 text-[13px] transition-[background-color,color,transform] duration-150 ease-out-strong active:scale-[0.97]',
              selected ? 'bg-primary font-semibold text-white' : 'text-muted hover:bg-surface',
            )}
          >
            {option.label}
          </button>
        )
      })}
    </div>
  )
}
