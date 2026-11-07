import { cn } from '../../lib/cn.ts'

const TONE = {
  primary: 'bg-blue',
  accent: 'bg-aqua',
  warning: 'bg-yellow',
  danger: 'bg-danger-solid',
  // Bốn nhóm ứng dụng: cùng màu với biểu đồ nên nhìn là biết nhóm nào.
  game: 'bg-cat-game',
  study: 'bg-cat-study',
  fun: 'bg-cat-fun',
  other: 'bg-cat-other',
} as const

export type ProgressTone = keyof typeof TONE

type Props = {
  value: number
  max: number
  tone?: ProgressTone
  label: string
  className?: string
  /** Trễ bao nhiêu ms trước khi thanh "mọc" lúc hiện ra, để nhiều thanh trong một danh sách lần lượt chạy. */
  delayMs?: number
}

/**
 * Thanh tiến độ. Khi đổi giá trị, phần màu co giãn bằng scaleX (không đổi width) nên mượt và không làm trình duyệt
 * tính lại bố cục. Lúc mới hiện ra thì "mọc" từ trái sang phải.
 */
export function ProgressBar({ value, max, tone = 'primary', label, className, delayMs = 0 }: Props) {
  const ratio = max > 0 ? Math.min(1, Math.max(0, value / max)) : 0
  return (
    <div
      role="progressbar"
      aria-label={label}
      aria-valuemin={0}
      aria-valuemax={max}
      aria-valuenow={Math.min(Math.max(value, 0), max)}
      className={cn('h-2.5 overflow-hidden rounded-full bg-gray-soft', className)}
    >
      <div
        className={cn(
          'h-full origin-left animate-rise-x rounded-full transition-transform duration-300 ease-out-strong',
          TONE[tone],
        )}
        style={{ transform: `scaleX(${ratio})`, animationDelay: `${delayMs}ms` }}
      />
    </div>
  )
}
