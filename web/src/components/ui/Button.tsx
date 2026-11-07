import { LoaderCircle } from 'lucide-react'
import type { LucideIcon } from 'lucide-react'
import type { ComponentProps } from 'react'
import { cn } from '../../lib/cn.ts'
import { BUTTON_BASE, SIZE, VARIANT } from './buttonStyle.ts'

type Props = ComponentProps<'button'> & {
  variant?: 'primary' | 'secondary' | 'ghost' | 'danger'
  size?: 'sm' | 'md'
  /** Đang xử lý: nút bị khóa (không bấm trùng được) và hiện vòng quay thay cho icon. */
  loading?: boolean
  icon?: LucideIcon
}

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
        BUTTON_BASE,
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
