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
  /** Ẩn dòng phụ khỏi màn hình cho thẻ gọn hơn. Nội dung vẫn hiện khi rê chuột vào thẻ và vẫn được trình đọc màn hình đọc. */
  subHidden?: boolean
}

/**
 * Thẻ số liệu màu nhạt, gọn (Tổng quan, Báo cáo): icon bên trái, bên phải nhãn nhỏ ở trên và số ở dưới, dòng phụ (nếu hiện) dưới cùng.
 * Phải đặt trong thẻ <dl>: nhãn là <dt>, số và dòng phụ là <dd>.
 */
export function StatCard({ tone, icon: Icon, label, value, sub, subHidden = false }: Props) {
  return (
    <div title={subHidden ? sub : undefined} className={cn('grid grid-cols-[36px_minmax(0,1fr)] items-center gap-x-3 rounded-xl px-3.5 py-3', TONE[tone].box)}>
      <span aria-hidden className={cn('col-start-1 row-span-3 row-start-1 grid size-9 place-items-center rounded-[10px] bg-surface', TONE[tone].icon)}>
        <Icon className="size-[18px]" />
      </span>
      <dt className="col-start-2 text-xs leading-[1.3] font-medium text-muted">{label}</dt>
      <dd className="col-start-2 text-[22px] leading-[1.15] font-bold tracking-tight tabular-nums">{value}</dd>
      <dd className={cn('col-start-2 text-xs leading-[1.3] text-muted', subHidden && 'sr-only')}>{sub}</dd>
    </div>
  )
}
