import { MessageCircle, Play, GraduationCap, Globe, Volume2, Wifi } from 'lucide-react'
import type { RefObject } from 'react'
import { Logo } from '../components/Logo.tsx'
import { formatClock, formatDate } from '../lib/time.ts'

type Props = {
  /** Giờ giả lập hiện tại. */
  now: string
  /** Có biểu tượng đồng hồ ở khay hay không. Gỡ app thì mất biểu tượng. */
  showTray: boolean
  trayOpen: boolean
  onToggleTray: () => void
  trayRef: RefObject<HTMLButtonElement | null>
}

const DECOR = [
  { icon: Globe, tile: 'bg-yellow-soft text-yellow-ink' },
  { icon: GraduationCap, tile: 'bg-blue-soft text-blue-ink' },
  { icon: Play, tile: 'bg-accent-soft text-accent' },
  { icon: MessageCircle, tile: 'bg-pink-soft text-pink-ink' },
]

/**
 * Thanh tác vụ của Windows giả. Biểu tượng đồng hồ luôn nằm ở khay khi app đang chạy:
 * trẻ phải thấy rõ app đang hoạt động, không ẩn (Quy định 4).
 */
export function Taskbar({ now, showTray, trayOpen, onToggleTray, trayRef }: Props) {
  return (
    <footer className="fixed inset-x-0 bottom-0 z-10 flex h-[52px] items-center justify-between border-t border-line bg-canvas px-3">
      <div className="flex items-center gap-2" aria-hidden>
        <span className="grid size-9 place-items-center rounded-lg">
          <svg width="20" height="20" viewBox="0 0 24 24">
            <rect x="3" y="3" width="8" height="8" rx="1.5" className="fill-primary" />
            <rect x="13" y="3" width="8" height="8" rx="1.5" className="fill-primary" />
            <rect x="3" y="13" width="8" height="8" rx="1.5" className="fill-primary" />
            <rect x="13" y="13" width="8" height="8" rx="1.5" className="fill-primary" />
          </svg>
        </span>
        {DECOR.map(({ icon: Icon, tile }) => (
          <span key={tile} className={`grid size-9 place-items-center rounded-lg ${tile}`}>
            <Icon className="size-[18px]" />
          </span>
        ))}
      </div>

      <div className="flex items-center gap-2">
        <span className="grid size-9 place-items-center text-muted" aria-hidden>
          <Wifi className="size-4" />
        </span>
        <span className="grid size-9 place-items-center text-muted" aria-hidden>
          <Volume2 className="size-4" />
        </span>
        {showTray && (
          <button
            ref={trayRef}
            type="button"
            onClick={onToggleTray}
            aria-expanded={trayOpen}
            aria-label="Giờ Xanh – đồng hồ"
            className="grid size-[38px] place-items-center rounded-lg border-2 border-primary bg-surface text-primary transition-transform duration-150 ease-out-strong active:scale-95"
          >
            <Logo variant="mono" className="size-6 text-ink" />
          </button>
        )}
        <div className="px-2 text-right text-xs leading-tight font-semibold tabular-nums">
          {formatClock(now)}
          <br />
          <span className="font-medium text-muted">{formatDate(now)}</span>
        </div>
      </div>
    </footer>
  )
}
