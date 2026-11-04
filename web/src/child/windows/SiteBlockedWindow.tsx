import { CircleCheck, Globe, ShieldAlert } from 'lucide-react'
import { Button } from '../../components/ui/Button.tsx'
import { isDomainBlocked } from '../../data/selectors.ts'
import type { Device } from '../../data/types.ts'
import { useStore } from '../../data/useStore.ts'
import { ChildWindow } from '../ChildWindow.tsx'

type Props = {
  device: Device
  domain: string
  onClose: () => void
  onOpenPolicy: () => void
}

/** Cửa sổ trình duyệt giả báo "Trang web này đang bị chặn". Ghi nhận tên miền thôi, không có nội dung trang nào (Quy định 4). */
export function SiteBlockedWindow({ device, domain, onClose, onOpenPolicy }: Props) {
  const { state, dispatch } = useStore()
  const blocked = isDomainBlocked(state, device.childId, domain)
  const pending = state.requests.find((r) => r.deviceId === device.id && r.kind === 'site' && r.domain === domain && r.status === 'pending')

  return (
    <ChildWindow title={`Trình duyệt - ${domain}`} onClose={onClose} width={720}>
      <div className="flex items-center gap-2.5 border-b border-line bg-surface px-4 py-2.5">
        <Globe className="size-4 text-faint" aria-hidden />
        <span className="flex-1 rounded-full bg-gray-soft px-4 py-1.5 text-[13px] text-muted">{domain}</span>
      </div>
      <div className="flex flex-col items-center gap-3 px-10 py-12 text-center">
        <span className={`grid size-[84px] place-items-center rounded-full ${blocked ? 'bg-danger-soft text-danger' : 'bg-accent-soft text-accent'}`}>
          {blocked ? <ShieldAlert className="size-10" aria-hidden /> : <CircleCheck className="size-10" aria-hidden />}
        </span>
        <h1 className="text-2xl font-bold">{blocked ? 'Không mở được trang này' : 'Trang này mở được rồi'}</h1>
        <p className="text-sm text-muted">
          <b className="text-ink">{domain}</b>
        </p>
        <p className="text-sm text-muted">{blocked ? 'Trang web này đang bị chặn. Bố mẹ đã chặn trang này.' : 'Bố mẹ vừa cho phép bạn vào trang này. Bạn tải lại trang là vào được.'}</p>

        <div className="mt-2 flex w-full max-w-[360px] flex-col gap-2">
          {blocked &&
            (pending ? (
              <p role="status" className="rounded-control bg-warning-soft px-3.5 py-3 text-sm font-medium text-warning">
                Đã gửi cho bố mẹ. Đang chờ bố mẹ trả lời.
              </p>
            ) : (
              <Button variant="primary" onClick={() => dispatch({ type: 'sendSiteRequest', deviceId: device.id, domain })}>
                Xin phép mở trang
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
      </div>
    </ChildWindow>
  )
}
