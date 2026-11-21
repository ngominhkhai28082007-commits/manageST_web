import type { LucideIcon } from 'lucide-react'
import { cn } from '../lib/cn.ts'

/** Màu chỉ còn ở ô icon (nền nhạt + icon đậm); thẻ luôn trắng. */
const TONE = {
  blue: 'bg-blue-soft text-blue-ink',
  green: 'bg-accent-soft text-accent',
  yellow: 'bg-yellow-soft text-yellow-ink',
  pink: 'bg-pink-soft text-pink-ink',
  red: 'bg-danger-soft text-danger',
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
 * Thẻ số liệu nền trắng có viền, gọn (Tổng quan, Báo cáo): ô icon màu nhạt bên trái, bên phải nhãn nhỏ ở trên và số ở dưới, dòng phụ (nếu hiện) dưới cùng.
 * Phải đặt trong thẻ <dl>: nhãn là <dt>, số và dòng phụ là <dd>.
 */
export function StatCard({ tone, icon: Icon, label, value, sub, subHidden = false }: Props) {
  return (
    // Đệm 13×11px + viền 1px = cùng chiều cao với thẻ không viền (đệm 14×12px).
    <div title={subHidden ? sub : undefined} className="grid grid-cols-[36px_minmax(0,1fr)] items-center gap-x-3 rounded-xl border border-line bg-surface px-[13px] py-[11px]">
      <span aria-hidden className={cn('col-start-1 row-span-3 row-start-1 grid size-9 place-items-center rounded-[10px]', TONE[tone])}>
        <Icon className="size-[18px]" />
      </span>
      <dt className="col-start-2 text-xs leading-[1.3] font-medium text-muted">{label}</dt>
      <dd className="col-start-2 text-[22px] leading-[1.15] font-bold tracking-tight tabular-nums">{value}</dd>
      <dd className={cn('col-start-2 text-xs leading-[1.3] text-muted', subHidden && 'sr-only')}>{sub}</dd>
    </div>
  )
}
