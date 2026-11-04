import { CircleCheck, ShieldAlert } from 'lucide-react'
import { Button } from '../../components/ui/Button.tsx'
import { activeAppBlock } from '../../data/selectors.ts'
import type { Device } from '../../data/types.ts'
import { useStore } from '../../data/useStore.ts'
import { ChildWindow } from '../ChildWindow.tsx'

type Props = {
  device: Device
  appId: string
  onClose: () => void
  onOpenPolicy: () => void
}

const ASK_MINUTES = 15

/** Trẻ mở một ứng dụng đang bị chặn: nói rõ vì sao và khi nào dùng lại được, kèm nút xin mở. */
export function AppBlockedWindow({ device, appId, onClose, onOpenPolicy }: Props) {
  const { state, dispatch } = useStore()
  const app = state.policies[device.childId]?.apps.find((a) => a.id === appId)
  const block = activeAppBlock(state, device.childId, appId)
  const pending = state.requests.find((r) => r.deviceId === device.id && r.kind === 'app' && r.appId === appId && r.status === 'pending')

  if (!app) return null

  return (
    <ChildWindow title={`${app.name} - Ứng dụng bị chặn`} onClose={onClose} width={520}>
      <div className="flex flex-col items-center gap-3 px-8 py-9 text-center">
        <span className={`grid size-[84px] place-items-center rounded-full ${block ? 'bg-danger-soft text-danger' : 'bg-accent-soft text-accent'}`}>
          {block ? <ShieldAlert className="size-10" aria-hidden /> : <CircleCheck className="size-10" aria-hidden />}
        </span>
        <h1 className="text-2xl font-bold">{block ? `${app.name} đang bị chặn` : `${app.name} mở được rồi`}</h1>
        {block ? (
          <>
            <p className="text-sm text-muted">Bố mẹ đã đặt quy tắc cho ứng dụng này.</p>
            <p className="rounded-xl bg-gray-soft px-4 py-3 text-sm">
              {block.reason}
              {block.until && (
                <>
                  <br />
                  <b>Bạn dùng lại được lúc {block.until}.</b>
                </>
              )}
            </p>
          </>
        ) : (
          <p className="text-sm text-muted">Bố mẹ vừa cho phép bạn dùng ứng dụng này. Bạn mở lại là dùng được.</p>
        )}

        <div className="mt-2 flex w-full flex-col gap-2">
          {block &&
            (pending ? (
              <p role="status" className="rounded-control bg-warning-soft px-3.5 py-3 text-sm font-medium text-warning">
                Đã gửi cho bố mẹ. Đang chờ bố mẹ trả lời.
              </p>
            ) : (
              <Button
                variant="primary"
                onClick={() =>
                  dispatch({ type: 'sendAppRequest', deviceId: device.id, appId, minutes: ASK_MINUTES, reason: 'Xin phép mở ứng dụng' })
                }
              >
                Xin mở ứng dụng này
              </Button>
            ))}
          <div className="flex gap-2">
            <Button className="flex-1" onClick={onOpenPolicy}>
              Xem quy tắc
            </Button>
            <Button className="flex-1" onClick={onClose}>
              Đóng
            </Button>
          </div>
        </div>
        {block && !pending && <p className="text-xs text-faint">Bố mẹ sẽ nhận được yêu cầu của bạn ngay khi bạn bấm.</p>}
      </div>
    </ChildWindow>
  )
}
