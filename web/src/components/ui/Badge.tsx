import type { ReactNode } from 'react'
import { cn } from '../../lib/cn.ts'

const TONE = {
  neutral: 'bg-gray-soft text-muted',
  primary: 'bg-primary-soft text-blue-ink',
  accent: 'bg-accent-soft text-accent',
  warning: 'bg-warning-soft text-warning',
  danger: 'bg-danger-soft text-danger',
} as const

export type BadgeTone = keyof typeof TONE

type Props = {
  tone: BadgeTone
  /** Chấm tròn nhỏ ở đầu, dùng cho trạng thái (Trực tuyến, Ngoại tuyến...). */
  dot?: boolean
  children: ReactNode
}

export function Badge({ tone, dot = false, children }: Props) {
  return (
    <span
      className={cn(
        'inline-flex h-[26px] items-center gap-1.5 rounded-full px-2.5 text-xs font-semibold whitespace-nowrap',
        TONE[tone],
      )}
    >
      {dot && <i aria-hidden className="size-2 rounded-full bg-current" />}
      {children}
    </span>
  )
}
