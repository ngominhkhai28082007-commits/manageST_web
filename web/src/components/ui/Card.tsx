import type { ReactNode } from 'react'
import { cn } from '../../lib/cn.ts'

type Props = {
  title?: ReactNode
  /** Nằm bên phải tiêu đề, thường là một liên kết "Xem tất cả". */
  action?: ReactNode
  children: ReactNode
  className?: string
}

export function Card({ title, action, children, className }: Props) {
  return (
    <section className={cn('min-w-0 rounded-card border border-line bg-surface p-5', className)}>
      {(title || action) && (
        <header className="mb-3 flex items-center justify-between gap-3">
          {title && <h2 className="text-base font-semibold">{title}</h2>}
          {action}
        </header>
      )}
      {children}
    </section>
  )
}
