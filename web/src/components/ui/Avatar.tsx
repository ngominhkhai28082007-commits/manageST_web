import { cn } from '../../lib/cn.ts'

const SIZE = {
  sm: 'size-7 text-[13px]',
  md: 'size-11 text-base',
  lg: 'size-14 text-[22px]',
} as const

const TONE = {
  pink: 'bg-pink-soft text-pink-ink',
  blue: 'bg-blue-soft text-blue-ink',
  yellow: 'bg-yellow-soft text-yellow-ink',
} as const

type Props = {
  name: string
  size?: keyof typeof SIZE
  tone?: keyof typeof TONE
}

/** Chữ cái đầu của tên gọi (từ cuối): "Bé An" -> "A". */
function initialOf(name: string): string {
  const last = name.trim().split(/\s+/).at(-1) ?? ''
  return last.charAt(0).toUpperCase() || '?'
}

export function Avatar({ name, size = 'md', tone = 'pink' }: Props) {
  return (
    <span
      role="img"
      aria-label={name}
      className={cn('grid shrink-0 place-items-center rounded-full font-bold', SIZE[size], TONE[tone])}
    >
      {initialOf(name)}
    </span>
  )
}
