import type { LucideIcon } from 'lucide-react'
import { Link } from 'react-router-dom'
import type { LinkProps } from 'react-router-dom'
import { cn } from '../../lib/cn.ts'
import { buttonStyle } from './buttonStyle.ts'

type Props = LinkProps & {
  variant?: 'primary' | 'secondary' | 'ghost' | 'danger'
  size?: 'sm' | 'md'
  icon?: LucideIcon
}

/** Liên kết chuyển trang nhưng trông như một nút. Dùng khi bấm là đi tới màn khác, không phải làm một việc tại chỗ. */
export function LinkButton({ variant = 'secondary', size = 'md', icon: Icon, className, children, ...rest }: Props) {
  return (
    <Link className={cn(buttonStyle(variant, size), className)} {...rest}>
      {Icon && <Icon className={size === 'sm' ? 'size-4' : 'size-[18px]'} aria-hidden />}
      {children}
    </Link>
  )
}
