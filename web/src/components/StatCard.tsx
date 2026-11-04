import type { LucideIcon } from 'lucide-react'
import { cn } from '../lib/cn.ts'

const TONE = {
  blue: { box: 'bg-blue-soft', icon: 'text-blue-ink' },
  green: { box: 'bg-accent-soft', icon: 'text-accent' },
  yellow: { box: 'bg-yellow-soft', icon: 'text-yellow-ink' },
  pink: { box: 'bg-pink-soft', icon: 'text-pink-ink' },
} as const

type Props = {
  tone: keyof typeof TONE
  icon: LucideIcon
  label: string
  value: string
  sub: string
}

/** Thẻ số liệu màu nhạt (Tổng quan, Báo cáo). Phải đặt trong thẻ <dl>: nhãn là <dt>, số và dòng phụ là <dd>. */
export function StatCard({ tone, icon: Icon, label, value, sub }: Props) {
  return (
    <div className={cn('relative flex flex-col gap-0.5 rounded-card px-[18px] py-4', TONE[tone].box)}>
      <dt className="text-[13px] font-medium text-muted">{label}</dt>
      <span
        aria-hidden
        className={cn('absolute top-3 right-3 grid size-[34px] place-items-center rounded-[10px] bg-surface', TONE[tone].icon)}
      >
        <Icon className="size-[18px]" />
      </span>
      <dd className="mt-3 text-[28px] leading-tight font-bold tracking-tight tabular-nums">{value}</dd>
      <dd className="text-xs text-muted">{sub}</dd>
    </div>
  )
}
