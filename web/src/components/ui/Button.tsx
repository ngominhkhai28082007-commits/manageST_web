import { LoaderCircle } from 'lucide-react'
import type { LucideIcon } from 'lucide-react'
import type { ComponentProps } from 'react'
import { cn } from '../../lib/cn.ts'

type Props = ComponentProps<'button'> & {
  variant?: 'primary' | 'secondary' | 'ghost' | 'danger'
  size?: 'sm' | 'md'
  /** Đang xử lý: nút bị khóa (không bấm trùng được) và hiện vòng quay thay cho icon. */
  loading?: boolean
  icon?: LucideIcon
}

const VARIANT = {
  primary: 'border-primary bg-primary text-white hover:border-primary-hover hover:bg-primary-hover',
  secondary: 'border-axis bg-surface text-ink hover:border-primary hover:bg-primary-soft',
  ghost: 'border-transparent bg-transparent text-muted hover:bg-primary-soft hover:text-ink',
  danger: 'border-danger-solid bg-danger-solid text-white hover:border-danger-solid-hover hover:bg-danger-solid-hover',
} as const

const SIZE = {
  md: 'h-11 px-[18px] text-sm',
  sm: 'h-10 px-3.5 text-[13px]',
} as const

export function Button({
  variant = 'secondary',
  size = 'md',
  loading = false,
  icon: Icon,
  disabled,
  type = 'button',
  className,
  children,
  ...rest
}: Props) {
  const blocked = Boolean(disabled) || loading
  const dimmed = Boolean(disabled) && !loading

  return (
    <button
      type={type}
      disabled={blocked}
      aria-busy={loading || undefined}
      className={cn(
        'inline-flex shrink-0 items-center justify-center gap-2 rounded-control border leading-none font-semibold whitespace-nowrap',
        'transition-[transform,background-color,border-color,color] duration-150 ease-out-strong',
        SIZE[size],
        dimmed ? 'cursor-not-allowed border-gray-soft bg-gray-soft text-faint' : VARIANT[variant],
        loading && 'cursor-progress',
        !blocked && 'active:scale-[0.97]',
        className,
      )}
      {...rest}
    >
      {loading ? (
        <LoaderCircle className="size-[18px] animate-spin" aria-hidden />
      ) : (
        Icon && <Icon className={size === 'sm' ? 'size-4' : 'size-[18px]'} aria-hidden />
      )}
      {children}
    </button>
  )
}
