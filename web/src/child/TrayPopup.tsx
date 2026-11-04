import { Clock, Moon, WifiOff } from 'lucide-react'
import { useRef } from 'react'
import { GroupBar } from '../components/charts/GroupBar.tsx'
import { Badge } from '../components/ui/Badge.tsx'
import { Button } from '../components/ui/Button.tsx'
import { getChildDashboard, isDeviceActive, nextLock } from '../data/selectors.ts'
import type { ChildRequest, Device } from '../data/types.ts'
import { useStore } from '../data/useStore.ts'
import { useDismiss } from '../lib/useDismiss.ts'
import { formatDuration } from '../lib/time.ts'
import type { RefObject } from 'react'

type Props = {
  childId: string
  device: Device
  /** Yêu cầu xin giờ đang chờ bố mẹ trả lời của máy này, nếu có. */
  pending: ChildRequest | undefined
  onClose: () => void
  /** Nút bật/tắt ở khay: bấm vào đó thì không coi là "bấm ra ngoài". */
  trayRef: RefObject<HTMLButtonElement | null>
  onRequestTime: () => void
  onOpenStatus: () => void
  onOpenTransparency: () => void
  onOpenPolicy?: () => void
}

/** Popup mở từ biểu tượng đồng hồ: còn bao nhiêu giờ, đã dùng vào việc gì, và các việc trẻ có thể làm. */
export function TrayPopup({ childId, device, pending, onClose, trayRef, onRequestTime, onOpenStatus, onOpenTransparency, onOpenPolicy }: Props) {
  const { state } = useStore()
  const root = useRef<HTMLDivElement>(null)
  useDismiss(true, root, onClose, trayRef)

  const dash = getChildDashboard(state, childId)
  const today = dash.last7.at(-1)
  const lock = nextLock(state, childId)
  const active = isDeviceActive(device)
  const offline = device.status === 'offline'
  const timeUp = dash.quota > 0 && dash.remaining === 0

  return (
    <div
      ref={root}
      role="region"
      aria-label="Đồng hồ quota của Giờ Xanh"
      className="fixed right-5 bottom-16 z-20 w-[360px] origin-bottom-right animate-pop overflow-hidden rounded-2xl border border-axis bg-surface shadow-float"
    >
      <div className="flex items-center justify-between gap-2 border-b border-line px-[18px] py-3.5">
        <div className="flex items-center gap-2.5 text-[15px] font-bold">
          <span className="grid size-8 place-items-center rounded-[9px] bg-primary text-white">
            <Clock className="size-[18px]" aria-hidden />
          </span>
          Giờ Xanh
        </div>
        {offline ? (
          <Badge tone="warning">
            <WifiOff className="size-3.5" aria-hidden />
            Mất kết nối mạng
          </Badge>
        ) : (
          <Badge tone="accent" dot>
            Đang hoạt động
          </Badge>
        )}
      </div>

      <div className="flex flex-col gap-4 px-[18px] pt-4 pb-[18px]">
        <div>
          <span className="text-[13px] text-muted">Còn lại hôm nay</span>
          <p className="mt-0.5 text-[38px] leading-[1.15] font-bold tracking-tight tabular-nums">
            {timeUp ? 'Đã hết giờ' : formatDuration(dash.remaining)}
          </p>
        </div>

        <div>
          <GroupBar byGroup={today?.byGroup ?? { 'Trò chơi': 0, 'Học tập': 0, 'Giải trí': 0, Khác: 0 }} total={dash.quota} />
          <div className="mt-2 flex justify-between text-xs text-muted">
            <span>Đã dùng {formatDuration(dash.used)}</span>
            <span>Quota {formatDuration(dash.quota)}</span>
          </div>
        </div>

        {lock && (
          <div className="flex items-center gap-2.5 rounded-xl border-2 border-dashed border-blue-light bg-blue-soft px-3.5 py-3 text-[13px] text-blue-ink">
            <Moon className="size-[18px] shrink-0" aria-hidden />
            Sắp tới: {lock.name.toLowerCase()} từ {lock.at}
          </div>
        )}

        <div className="flex flex-col gap-2">
          {pending ? (
            <>
              <Button variant="primary" className="w-full" onClick={onOpenStatus}>
                Xem yêu cầu đang chờ
              </Button>
              <p className="text-xs text-muted">
                Bạn đã xin thêm {formatDuration(pending.minutes ?? 0)}. Khi còn yêu cầu đang chờ, bạn chưa gửi thêm được.
              </p>
            </>
          ) : (
            <Button variant="primary" className="w-full" disabled={!active} onClick={onRequestTime}>
              Xin thêm giờ
            </Button>
          )}
          <Button className="w-full" onClick={onOpenTransparency}>
            Màn hình minh bạch
          </Button>
        </div>

        <div className="flex items-center justify-between text-xs text-faint">
          <span>{dash.lastSyncLabel ? `Cập nhật lúc ${dash.lastSyncLabel}.` : 'Chưa có dữ liệu.'}</span>
          {onOpenPolicy && (
            <button type="button" onClick={onOpenPolicy} className="rounded-md text-xs font-semibold text-primary underline underline-offset-4">
              Chính sách
            </button>
          )}
        </div>
      </div>
    </div>
  )
}
