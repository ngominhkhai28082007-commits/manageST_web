import { cn } from '../../lib/cn.ts'

export const VARIANT = {
  primary: 'border-primary bg-primary text-white hover:border-primary-hover hover:bg-primary-hover',
  secondary: 'border-axis bg-surface text-ink hover:border-primary hover:bg-primary-soft',
  ghost: 'border-transparent bg-transparent text-muted hover:bg-primary-soft hover:text-ink',
  danger: 'border-danger-solid bg-danger-solid text-white hover:border-danger-solid-hover hover:bg-danger-solid-hover',
} as const

export const SIZE = {
  md: 'h-11 px-[18px] text-sm',
  sm: 'h-10 px-3.5 text-[13px]',
} as const

/** Phần class giống nhau giữa nút và liên kết trông như nút (hình dạng, chữ, hiệu ứng nhấn). */
export const BUTTON_BASE = cn(
  'inline-flex shrink-0 items-center justify-center gap-2 rounded-control border leading-none font-semibold whitespace-nowrap',
  'transition-[transform,background-color,border-color,color] duration-150 ease-out-strong',
)

/** Class của một nút bình thường (chưa khóa). Dùng cho LinkButton để liên kết trông y hệt nút. */
export function buttonStyle(variant: keyof typeof VARIANT, size: keyof typeof SIZE): string {
  return cn(BUTTON_BASE, 'active:scale-[0.97]', SIZE[size], VARIANT[variant])
}
