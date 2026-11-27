import { useEffect, useRef } from 'react'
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
  /** digits: chỉ chữ số (mã xác minh). code: chữ in hoa và số (mã ghép nối 8 ký tự), ô nhỏ hơn để vừa màn điện thoại. */
  charset?: 'digits' | 'code'
  /** center: giữa màn (màn đăng nhập, ghép nối). start: thẳng lề trái với chữ phía trên (trong thẻ cài đặt). */
  align?: 'center' | 'start'
}

/**
 * Ô nhập mã nhiều số (mã ghép nối, mã xác minh): mỗi số một ô, gõ xong tự nhảy sang ô kế,
 * Backspace lùi lại, dán một lần cả dãy số cũng được. Giá trị luôn là một chuỗi chỉ gồm chữ số.
 */
export function OtpInput({ value, onChange, length = 6, label, invalid = false, autoFocus = false, charset = 'digits', align = 'center' }: Props) {
  const clean = (raw: string) => (charset === 'digits' ? raw.replace(/\D/g, '') : raw.toUpperCase().replace(/[^A-Z0-9]/g, ''))
  const refs = useRef<(HTMLInputElement | null)[]>([])
  const focus = (i: number) => refs.current[Math.min(Math.max(i, 0), length - 1)]?.focus()

  // Gõ rất nhanh (hoặc trình duyệt tự điền mã) có thể bắn nhiều phím trước khi React kịp vẽ lại; nếu mỗi phím cứ đọc `value`
  // cũ thì các số trước bị mất. Nên giữ bản mới nhất ở đây và cập nhật ngay khi có phím.
  const latest = useRef(value)
  useEffect(() => {
    latest.current = value
  }, [value])
  const commit = (next: string) => {
    latest.current = next
    onChange(next)
  }

  const onType = (i: number, raw: string) => {
    const digits = clean(raw)
    if (!digits) return
    // Nhiều số vào một ô cùng lúc là trình duyệt tự điền mã SMS (autocomplete="one-time-code") hoặc dán bằng cách khác:
    // chia cho các ô từ ô này trở đi. Một số thì là gõ phím bình thường: ghi đè ô này.
    const chars = latest.current.split('')
    const at = Math.min(i, chars.length)
    const typed = digits.length > 1 ? digits : digits.slice(-1)
    chars.splice(at, digits.length > 1 ? typed.length : 1, ...typed)
    commit(chars.join('').slice(0, length))
    focus(at + typed.length)
  }

  const onKeyDown = (i: number, e: KeyboardEvent) => {
    if (e.key === 'Backspace') {
      e.preventDefault()
      const current = latest.current
      if (current[i] !== undefined) {
        commit(current.slice(0, i) + current.slice(i + 1))
      } else {
        commit(current.slice(0, Math.max(i - 1, 0)) + current.slice(i))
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
    const digits = clean(e.clipboardData.getData('text')).slice(0, length)
    if (!digits) return
    e.preventDefault()
    commit(digits)
    focus(digits.length >= length ? length - 1 : digits.length)
  }

  return (
    <div role="group" aria-label={label} className={cn('flex', align === 'center' ? 'justify-center' : 'justify-start', charset === 'code' ? 'gap-1.5 sm:gap-2' : 'gap-2 min-[440px]:gap-2.5')}>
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
          inputMode={charset === 'digits' ? 'numeric' : 'text'}
          autoCapitalize={charset === 'code' ? 'characters' : undefined}
          autoCorrect="off"
          spellCheck={false}
          autoComplete={charset === 'digits' && i === 0 ? 'one-time-code' : 'off'}
          autoFocus={autoFocus && i === 0}
          aria-label={`${charset === 'digits' ? 'Chữ số' : 'Ký tự'} ${i + 1} trên ${length}`}
          aria-invalid={invalid || undefined}
          className={cn(
            'rounded-xl border bg-surface p-0 text-center font-semibold tabular-nums transition-[border-color] duration-150 focus:border-2 focus:border-primary',
            // Mã dài hơn 8 ký tự (mã dự phòng 10 ký tự) dùng ô nhỏ cố định để vừa cả trong hộp thoại hẹp.
            charset === 'code' && length > 8
              ? 'h-11 w-8 text-lg'
              : charset === 'code'
                ? 'h-12 w-8 text-lg min-[400px]:h-[52px] min-[400px]:w-9 min-[400px]:text-xl sm:h-[60px] sm:w-12 sm:text-2xl'
                : 'h-12 w-10 text-xl min-[440px]:h-[60px] min-[440px]:w-14 min-[440px]:text-2xl',
            charset === 'code' && i === length / 2 && 'ml-2 sm:ml-3',
            invalid ? 'border-2 border-danger-solid' : 'border-axis',
          )}
        />
      ))}
    </div>
  )
}
