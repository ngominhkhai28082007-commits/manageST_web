import { useRef, useState } from 'react'
import type { KeyboardEvent } from 'react'
import { GRID_CELLS, lockGrid, lockSchedulesFromGrid, studyGrid } from '../../data/schedule.ts'
import type { Schedule } from '../../data/types.ts'
import { cn } from '../../lib/cn.ts'
import { DAY_KEYS, DAY_NAMES } from '../../lib/time.ts'

const cellTime = (cell: number): string => {
  const minutes = (cell % GRID_CELLS) * 30
  return `${String(Math.floor(minutes / 60)).padStart(2, '0')}:${String(minutes % 60).padStart(2, '0')}`
}

/**
 * Ma trận 7×48 của lịch tuần (đề F1.2): mỗi ô là nửa giờ của một ngày. Ô xanh dương là giờ máy bị khóa, ô vàng là giờ chặn trò chơi
 * (chỉ để xem), ô xanh nhạt là giờ được dùng. Bấm một ô để đổi; kéo chuột qua nhiều ô để tô một lượt.
 * Sửa ở đây là sửa các khung "Khóa máy" ở danh sách bên dưới; không có hiệu ứng chuyển động vì thao tác lặp đi lặp lại rất nhiều lần.
 */
export function WeekGrid({ schedules, onChange }: { schedules: Schedule[]; onChange: (next: Schedule[]) => void }) {
  const locks = lockGrid(schedules)
  const study = studyGrid(schedules)
  const [focus, setFocus] = useState<[number, number]>([0, 0])
  const paint = useRef<{ value: boolean; from: [number, number] } | null>(null)
  const cells = useRef<Map<string, HTMLButtonElement>>(new Map())

  const apply = (changes: [number, number][], value: boolean) => {
    const next = locks.map((row) => [...row])
    for (const [day, cell] of changes) next[day]![cell] = value
    onChange([...lockSchedulesFromGrid(next, schedules), ...schedules.filter((s) => s.kind !== 'lock')])
  }

  const move = (day: number, cell: number) => {
    setFocus([day, cell])
    cells.current.get(`${day}-${cell}`)?.focus()
  }
  const onKey = (e: KeyboardEvent, day: number, cell: number) => {
    const step: Record<string, [number, number]> = { ArrowLeft: [0, -1], ArrowRight: [0, 1], ArrowUp: [-1, 0], ArrowDown: [1, 0] }
    const delta = step[e.key]
    if (!delta) return
    e.preventDefault()
    move(Math.min(6, Math.max(0, day + delta[0])), Math.min(GRID_CELLS - 1, Math.max(0, cell + delta[1])))
  }

  return (
    <div className="flex flex-col gap-2">
      <div className="overflow-x-auto pb-1">
        <div
          role="group"
          aria-label="Lịch tuần theo từng nửa giờ"
          className="grid min-w-[760px] select-none"
          style={{ gridTemplateColumns: `34px repeat(${GRID_CELLS}, minmax(0, 1fr))`, rowGap: 2 }}
          onPointerUp={() => (paint.current = null)}
          onPointerLeave={() => (paint.current = null)}
        >
          <span />
          {Array.from({ length: 8 }, (_, i) => (
            <span key={i} aria-hidden className="text-xs text-faint tabular-nums" style={{ gridColumn: 'span 6' }}>
              {i * 3}h
            </span>
          ))}
          {DAY_KEYS.map((day, d) => (
            <div key={day} className="contents">
              <span className="self-center text-xs font-semibold text-muted">{day}</span>
              {Array.from({ length: GRID_CELLS }, (_, c) => {
                const locked = locks[d]![c]!
                const studying = !locked && study[d]![c]!
                const label = `${DAY_NAMES[day]} ${cellTime(c)} đến ${cellTime(c + 1)}: ${locked ? 'khóa máy' : studying ? 'chặn trò chơi' : 'được dùng'}`
                return (
                  <button
                    key={c}
                    ref={(el) => {
                      if (el) cells.current.set(`${d}-${c}`, el)
                      else cells.current.delete(`${d}-${c}`)
                    }}
                    type="button"
                    aria-pressed={locked}
                    aria-label={label}
                    title={label}
                    tabIndex={focus[0] === d && focus[1] === c ? 0 : -1}
                    onFocus={() => setFocus([d, c])}
                    onKeyDown={(e) => onKey(e, d, c)}
                    onPointerDown={(e) => {
                      if (e.pointerType === 'mouse' && e.button === 0) paint.current = { value: !locked, from: [d, c] }
                    }}
                    onPointerEnter={() => {
                      const p = paint.current
                      if (!p) return
                      const [fromDay, fromCell] = p.from
                      if (fromDay === d && fromCell === c) return
                      p.from = [d, c]
                      // Chuột đi nhanh có thể nhảy qua vài ô: tô trọn đoạn từ ô trước tới ô này nếu cùng một ngày.
                      const low = Math.min(fromCell, c)
                      const span = fromDay === d ? Array.from({ length: Math.abs(c - fromCell) + 1 }, (_, i): [number, number] => [d, low + i]) : [[fromDay, fromCell] as [number, number], [d, c] as [number, number]]
                      apply(span, p.value)
                    }}
                    onClick={() => apply([[d, c]], !locked)}
                    className={cn(
                      'h-6 border-r border-surface outline-offset-1 focus-visible:z-10 focus-visible:outline-2 focus-visible:outline-ink',
                      locked ? 'bg-primary' : studying ? 'bg-yellow' : 'bg-accent-soft',
                    )}
                  />
                )
              })}
            </div>
          ))}
        </div>
      </div>
      <ul className="flex flex-wrap gap-x-4 gap-y-1 text-xs text-muted" aria-hidden>
        <li className="flex items-center gap-1.5">
          <span className="size-3 rounded-sm bg-primary" /> Khóa máy
        </li>
        <li className="flex items-center gap-1.5">
          <span className="size-3 rounded-sm bg-yellow" /> Chặn trò chơi (sửa ở danh sách bên dưới)
        </li>
        <li className="flex items-center gap-1.5">
          <span className="size-3 rounded-sm bg-accent-soft" /> Được dùng (tính vào quota)
        </li>
      </ul>
    </div>
  )
}
