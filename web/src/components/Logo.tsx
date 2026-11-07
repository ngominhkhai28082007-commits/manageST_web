import { cn } from '../lib/cn.ts'

/**
 * Logo Giờ Xanh: vòng đồng hồ hở ở góc trên bên phải, chiếc lá mọc ra từ chỗ hở, kim phút lên 12 và kim giờ xuống phải.
 * Số đo lấy từ bản SVG gốc (khung 512 x 512) nên mọi nơi dùng chung một hình.
 *
 * - tile: ô vuông bo tròn nền xanh, hình trắng (thanh menu, đăng nhập, trang giới thiệu, hộp đồng hồ của trẻ)
 * - mark: chỉ có hình, ba màu, đặt trên nền sáng
 * - mono: một màu theo `currentColor` (nút ở khay hệ thống); gân lá là khe hở cùng màu nền thẻ nên dùng trên nền trắng
 */
const RING = 'M414.26 240.72A159 159 0 1 1 282.28 99.19'
const HANDS = 'M256 178L256 256L314 288'
const LEAF_TOP = 'M0 0C40.92 -69.44 133.92 -63.88 186 0Z'
const LEAF_BOTTOM = 'M0 0C40.92 69.44 133.92 63.88 186 0Z'
const VEIN = 'M4 0L167.4 0'

type Variant = 'tile' | 'mark' | 'mono'

type Props = {
  variant?: Variant
  className?: string
  /** Có `label` thì logo là một hình có tên (trình đọc màn hình đọc ra); không có thì chỉ để trang trí vì đã có chữ "Giờ Xanh" bên cạnh. */
  label?: string
}

export function Logo({ variant = 'tile', className, label }: Props) {
  const line = variant === 'tile' ? 'stroke-white' : variant === 'mark' ? 'stroke-primary-hover' : 'stroke-current'
  const top = variant === 'mono' ? 'fill-current' : 'fill-leaf'
  const bottom = variant === 'mono' ? 'fill-current' : 'fill-leaf-dark'
  const vein = variant === 'mono' ? 'stroke-surface' : 'stroke-white/85'

  return (
    <svg viewBox="0 0 512 512" {...(label ? { role: 'img', 'aria-label': label } : { 'aria-hidden': true })} className={cn('shrink-0', className)}>
      {variant === 'tile' && <rect width="512" height="512" rx="112" className="fill-primary" />}
      <path d={RING} fill="none" strokeWidth={36} strokeLinecap="round" className={line} />
      <path d={HANDS} fill="none" strokeWidth={24} strokeLinecap="round" strokeLinejoin="round" className={line} />
      <g transform="translate(320 192) rotate(-42)">
        <path d={LEAF_TOP} className={top} />
        <path d={LEAF_BOTTOM} className={bottom} />
        <path d={VEIN} fill="none" strokeWidth={5} strokeLinecap="round" className={vein} />
      </g>
    </svg>
  )
}
