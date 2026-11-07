import { useId } from 'react'
import { cn } from '../../lib/cn.ts'
import { DONUT, donutShapes } from './donut.ts'

/** Một đoạn của vòng: giá trị quyết định độ dài; các class màu là chuỗi nguyên để Tailwind nhận ra. */
export type DonutPiece = {
  key: string
  value: number
  /** Chữ trong viên thuốc, vd "21%". */
  label: string
  /** Màu đặc của đoạn (class `fill-*`). Đoạn "còn lại" (hatched) dùng nền sọc nên không cần. */
  fill?: string
  /** Màu nền nhạt của viên thuốc (class `fill-*`). */
  tint: string
  /** Màu viền viên thuốc, đường nối và chấm (class `stroke-*`). */
  edge: string
  /** Đoạn "còn lại": vẽ bằng nền sọc thay vì màu đặc. */
  hatched?: boolean
}

type Props = {
  pieces: DonutPiece[]
  /** Chữ ở giữa vòng. `over` tô đỏ số lớn (vượt quota). */
  center: { big: string; small: string; over?: boolean; size?: number }
  'aria-label': string
}

/**
 * Vòng tròn dày chia đoạn, mỗi đoạn có viên thuốc ghi phần trăm nối bằng đường kẻ có chấm.
 * Hình học nằm trong donut.ts; ở đây chỉ ghép màu và chữ vào.
 */
export function Donut({ pieces, center, 'aria-label': ariaLabel }: Props) {
  // id của mẫu sọc phải khác nhau giữa các vòng cùng nằm trên một trang; bỏ dấu ":" cho an toàn trong url(#...).
  const hatchId = `hatch-${useId().replaceAll(':', '')}`
  const shapes = donutShapes(pieces.map((p) => ({ key: p.key, value: p.value })))
  const byKey = new Map(pieces.map((p) => [p.key, p]))

  return (
    <svg viewBox={`0 0 ${DONUT.width} ${DONUT.height}`} role="img" aria-label={ariaLabel} className="mx-auto block w-full max-w-[300px]">
      <defs>
        <pattern id={hatchId} width={7} height={7} patternUnits="userSpaceOnUse" patternTransform="rotate(40)">
          <rect width={7} height={7} className="fill-canvas" />
          <rect width={3} height={7} className="fill-axis" />
        </pattern>
      </defs>

      {shapes.length === 0 && (
        <circle cx={DONUT.cx} cy={DONUT.cy} r={(DONUT.outer + DONUT.inner) / 2} fill="none" strokeWidth={DONUT.outer - DONUT.inner} className="stroke-gray-soft" />
      )}

      {shapes.map((s, i) => {
        const p = byKey.get(s.key)!
        return (
          <path
            key={s.key}
            d={s.path}
            className={cn('animate-fade-in', p.hatched ? 'stroke-axis' : p.fill)}
            fill={p.hatched ? `url(#${hatchId})` : undefined}
            strokeWidth={p.hatched ? 1 : undefined}
            style={{ animationDelay: `${i * 80}ms` }}
          />
        )
      })}

      {shapes.map((s, i) => {
        const p = byKey.get(s.key)!
        return (
          <g key={s.key} className="animate-fade-in" style={{ animationDelay: `${240 + i * 80}ms` }}>
            <line x1={s.dot.x} y1={s.dot.y} x2={s.pill.x} y2={s.pill.y} strokeWidth={1.5} className={p.edge} />
            <circle cx={s.dot.x} cy={s.dot.y} r={3.5} strokeWidth={1.5} className={cn('fill-surface', p.edge)} />
            <rect
              x={s.pill.x - DONUT.pill.width / 2}
              y={s.pill.y - DONUT.pill.height / 2}
              width={DONUT.pill.width}
              height={DONUT.pill.height}
              rx={DONUT.pill.height / 2}
              strokeWidth={1}
              className={cn(p.tint, p.edge)}
            />
            <text x={s.pill.x} y={s.pill.y + 4} textAnchor="middle" className="fill-ink text-xs font-bold">
              {p.label}
            </text>
          </g>
        )
      })}

      <text
        x={DONUT.cx}
        y={DONUT.cy + 4}
        textAnchor="middle"
        className={cn('font-bold', center.over ? 'fill-danger' : 'fill-ink')}
        style={{ fontSize: center.size ?? 30 }}
      >
        {center.big}
      </text>
      <text x={DONUT.cx} y={DONUT.cy + 24} textAnchor="middle" className={cn('text-xs', center.over ? 'fill-danger font-semibold' : 'fill-faint')}>
        {center.small}
      </text>
    </svg>
  )
}
