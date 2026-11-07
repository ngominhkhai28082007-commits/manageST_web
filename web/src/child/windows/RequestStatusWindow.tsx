import { Ban, Check, Clock, X } from 'lucide-react'
import type { ReactNode } from 'react'
import { Button } from '../../components/ui/Button.tsx'
import { isDeviceActive, remainingToday } from '../../data/selectors.ts'
import { useStore } from '../../data/useStore.ts'
import { formatClock, formatDuration } from '../../lib/time.ts'
import { ChildWindow } from '../ChildWindow.tsx'

type Props = {
  deviceId: string
  onClose: () => void
  /** Bị từ chối hoặc đã hủy thì cho xin lại. */
  onRequestAgain: () => void
}

function Shell({ icon, title, children, actions }: { icon: ReactNode; title: string; children: ReactNode; actions: ReactNode }) {
  return (
    <div className="mx-auto flex min-h-[420px] w-full max-w-[360px] flex-col items-center gap-2.5 px-7 pt-8 pb-7 text-center">
      <div className="mt-1.5">{icon}</div>
      <h2 className="mt-2 text-[22px] font-bold">{title}</h2>
      {children}
      <div className="grow" />
      <div className="flex w-full flex-col gap-2">{actions}</div>
    </div>
  )
}

/**
 * Trạng thái yêu cầu xin giờ gần nhất của máy này: đang chờ, được duyệt hoặc bị từ chối.
 * Khi phụ huynh bấm ở tab khác, dữ liệu đổi và cửa sổ này tự đổi theo (không cần tải lại).
 */
export function RequestStatusWindow({ deviceId, onClose, onRequestAgain }: Props) {
  const { state, dispatch } = useStore()
  const device = state.devices.find((d) => d.id === deviceId)
  const mine = state.requests
    .filter((r) => r.deviceId === deviceId && r.kind === 'time')
    .toSorted((a, b) => b.createdAt.localeCompare(a.createdAt))
  // Yêu cầu đang chờ luôn được ưu tiên: đó mới là thứ trẻ đang đợi và là thứ làm khóa nút "Xin thêm giờ".
  const latest = mine.find((r) => r.status === 'pending') ?? mine[0]

  const close = <Button variant="primary" className="w-full" onClick={onClose}>Đóng</Button>
  const canAskAgain = device !== undefined && isDeviceActive(device)

  let body: ReactNode
  if (!latest) {
    body = (
      <Shell icon={<Clock className="size-16 text-faint" aria-hidden />} title="Chưa có yêu cầu nào" actions={close}>
        <p className="text-sm text-muted">Khi bạn xin thêm giờ, trạng thái sẽ hiện ở đây.</p>
      </Shell>
    )
  } else if (latest.status === 'pending') {
    body = (
      <Shell
        icon={
          <svg width="84" height="84" viewBox="0 0 84 84" role="img" aria-label="Đang chờ bố mẹ trả lời">
            <circle
              cx="42"
              cy="42"
              r="37"
              fill="none"
              strokeWidth="5"
              strokeDasharray="10 9"
              strokeLinecap="round"
              className="origin-center animate-wait stroke-yellow [transform-box:fill-box]"
            />
            <g transform="translate(30 30)" fill="none" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" className="stroke-yellow-ink">
              <circle cx="12" cy="12" r="10" />
              <polyline points="12 6 12 12 16 14" />
            </g>
          </svg>
        }
        title="Đã gửi cho bố mẹ"
        actions={
          <>
            <Button className="w-full" onClick={() => dispatch({ type: 'cancelRequest', requestId: latest.id })}>
              Hủy yêu cầu
            </Button>
            <Button variant="ghost" className="w-full" onClick={onClose}>
              Đóng
            </Button>
          </>
        }
      >
        <p role="status" className="text-sm leading-relaxed text-muted">
          Xin thêm {formatDuration(latest.minutes ?? 0)} · {latest.reason}
          <br />
          Gửi lúc {formatClock(latest.createdAt)}. Đang chờ bố mẹ trả lời...
        </p>
        <p className="text-xs text-faint">Khi còn yêu cầu đang chờ, bạn chưa gửi thêm được.</p>
      </Shell>
    )
  } else if (latest.status === 'approved') {
    const granted = latest.grantedMinutes ?? latest.minutes ?? 0
    const command = state.commands.find((c) => c.id === latest.commandId)
    body = (
      <Shell
        icon={
          <span className="grid size-[84px] place-items-center rounded-full bg-accent text-white">
            <Check className="size-[42px]" strokeWidth={2.6} aria-hidden />
          </span>
        }
        title="Bố mẹ đã đồng ý"
        actions={close}
      >
        <p role="status" className="text-sm text-muted">
          Bố mẹ cho thêm {formatDuration(granted)}
          {granted !== latest.minutes && latest.minutes ? ` (bạn xin ${formatDuration(latest.minutes)})` : ''}.
        </p>
        <div className="mt-1.5 w-full rounded-xl bg-accent-soft p-3.5 text-[15px] font-bold text-accent tabular-nums">
          Còn lại hôm nay: {formatDuration(remainingToday(state, latest.childId))}
        </div>
        {command && command.state !== 'applied' && <p className="text-xs text-muted">Máy đang cập nhật giờ cho bạn…</p>}
        {latest.parentMessage && <p className="text-xs text-muted">Bố mẹ nhắn: {latest.parentMessage}</p>}
      </Shell>
    )
  } else if (latest.status === 'rejected') {
    body = (
      <Shell
        icon={
          <span className="grid size-[84px] place-items-center rounded-full bg-danger-soft text-danger">
            <X className="size-[42px]" strokeWidth={2.6} aria-hidden />
          </span>
        }
        title="Bố mẹ chưa đồng ý lần này"
        actions={
          <>
            {canAskAgain && (
              <Button variant="primary" className="w-full" onClick={onRequestAgain}>
                Xin lại
              </Button>
            )}
            <Button className="w-full" onClick={onClose}>
              Đóng
            </Button>
          </>
        }
      >
        <p role="status" className="text-sm text-muted">Bạn có thể nói chuyện với bố mẹ, rồi xin lại sau.</p>
        {latest.parentMessage && <p className="text-xs text-muted">Bố mẹ nhắn: {latest.parentMessage}</p>}
      </Shell>
    )
  } else {
    body = (
      <Shell
        icon={
          <span className="grid size-[84px] place-items-center rounded-full bg-gray-soft text-muted">
            <Ban className="size-10" aria-hidden />
          </span>
        }
        title="Yêu cầu đã được hủy"
        actions={
          <>
            {canAskAgain && (
              <Button variant="primary" className="w-full" onClick={onRequestAgain}>
                Xin giờ mới
              </Button>
            )}
            <Button className="w-full" onClick={onClose}>
              Đóng
            </Button>
          </>
        }
      >
        <p role="status" className="text-sm text-muted">Yêu cầu này không còn được gửi tới bố mẹ nữa.</p>
      </Shell>
    )
  }

  return (
    <ChildWindow title="Yêu cầu xin thêm giờ" onClose={onClose} width={440}>
      {body}
    </ChildWindow>
  )
}
