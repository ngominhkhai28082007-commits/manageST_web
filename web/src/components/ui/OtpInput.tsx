import { useRef } from 'react'
import type { ClipboardEvent, KeyboardEvent } from 'react'
import { cn } from '../../lib/cn.ts'

type Props = {
  /** Các chữ số đã nhập, chưa đủ thì ngắn hơn `length`. */
  value: string
  onChange: (value: string) => void
  length?: number
  label: string
  /** Viền đỏ khi mã sai. */
  invalid?: boolean
  autoFocus?: boolean
}

/**
 * Ô nhập mã nhiều số (mã ghép nối, mã xác minh): mỗi số một ô, gõ xong tự nhảy sang ô kế,
 * Backspace lùi lại, dán một lần cả dãy số cũng được. Giá trị luôn là một chuỗi chỉ gồm chữ số.
 */
export function OtpInput({ value, onChange, length = 6, label, invalid = false, autoFocus = false }: Props) {
  const refs = useRef<(HTMLInputElement | null)[]>([])
  const focus = (i: number) => refs.current[Math.min(Math.max(i, 0), length - 1)]?.focus()

  const onType = (i: number, raw: string) => {
    const digit = raw.replace(/\D/g, '').slice(-1)
    if (!digit) return
    const chars = value.split('')
    chars[Math.min(i, chars.length)] = digit
    onChange(chars.join('').slice(0, length))
    focus(i + 1)
  }

  const onKeyDown = (i: number, e: KeyboardEvent) => {
    if (e.key === 'Backspace') {
      e.preventDefault()
      if (value[i] !== undefined) {
        onChange(value.slice(0, i) + value.slice(i + 1))
      } else {
        onChange(value.slice(0, Math.max(i - 1, 0)) + value.slice(i))
        focus(i - 1)
      }
    } else if (e.key === 'ArrowLeft') {
      e.preventDefault()
      focus(i - 1)
    } else if (e.key === 'ArrowRight') {
      e.preventDefault()
      focus(i + 1)
    }
  }

  const onPaste = (e: ClipboardEvent) => {
    const digits = e.clipboardData.getData('text').replace(/\D/g, '').slice(0, length)
    if (!digits) return
    e.preventDefault()
    onChange(digits)
    focus(digits.length >= length ? length - 1 : digits.length)
  }

  return (
    <div role="group" aria-label={label} className="flex justify-center gap-2.5">
      {Array.from({ length }, (_, i) => (
        <input
          key={i}
          ref={(el) => {
            refs.current[i] = el
          }}
          value={value[i] ?? ''}
          onChange={(e) => onType(i, e.target.value)}
          onKeyDown={(e) => onKeyDown(i, e)}
          onPaste={onPaste}
          onFocus={(e) => e.target.select()}
          inputMode="numeric"
          autoComplete={i === 0 ? 'one-time-code' : 'off'}
          autoFocus={autoFocus && i === 0}
          aria-label={`Chữ số ${i + 1} trên ${length}`}
          aria-invalid={invalid || undefined}
          className={cn(
            'h-[60px] w-14 rounded-xl border bg-surface p-0 text-center text-2xl font-semibold tabular-nums transition-[border-color] duration-150 focus:border-2 focus:border-primary',
            invalid ? 'border-2 border-danger-solid' : 'border-axis',
          )}
        />
      ))}
    </div>
  )
}
