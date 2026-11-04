import { ChevronDown, FlaskConical } from 'lucide-react'
import { useState } from 'react'
import { Button } from '../components/ui/Button.tsx'
import { LinkButton } from '../components/ui/LinkButton.tsx'
import { isDeviceActive } from '../data/selectors.ts'
import type { Device } from '../data/types.ts'
import { useRemote } from '../data/remote/useRemote.ts'
import { useStore } from '../data/useStore.ts'
import { dateOf } from '../lib/time.ts'
import { cn } from '../lib/cn.ts'

type Props = {
  device: Device
  /** Bỏ trống thì nút ẩn đi (máy chủ thật chưa có ứng dụng / tên miền nào bị chặn để thử). */
  onOpenApp?: (() => void) | undefined
  appLabel?: string | undefined
  onOpenSite?: (() => void) | undefined
  siteLabel?: string | undefined
}

/**
 * Bảng điều khiển demo, chỉ có ở bản bấm thử. Nó tạo ra các tình huống để trình bày (hết giờ, mất mạng...) mà không phải đợi.
 * Có nhãn rõ để không ai nhầm đây là một tính năng của sản phẩm.
 */
export function DemoPanel({ device, onOpenApp, appLabel, onOpenSite, siteLabel }: Props) {
  const { state, dispatch } = useStore()
  const remote = useRemote()
  const [open, setOpen] = useState(false)
  const active = isDeviceActive(device)
  const online = device.status === 'online'

  return (
    <div className="fixed top-4 left-4 z-30 flex w-[300px] flex-col items-start gap-2">
      <button
        type="button"
        aria-expanded={open}
        aria-controls="demo-panel"
        onClick={() => setOpen((v) => !v)}
        className="inline-flex h-10 items-center gap-2 rounded-full border border-axis bg-surface px-4 text-[13px] font-semibold shadow-float transition-[transform,background-color] duration-150 ease-out-strong hover:bg-primary-soft active:scale-[0.97]"
      >
        <FlaskConical className="size-4 text-primary" aria-hidden />
        Công cụ demo
        <ChevronDown className={cn('size-4 transition-transform duration-200 ease-out-strong', open && 'rotate-180')} aria-hidden />
      </button>

      {open && (
        <div id="demo-panel" className="flex w-full animate-menu-in origin-top-left flex-col gap-2 rounded-card border border-axis bg-surface p-3.5 shadow-float">
          <p className="text-xs text-muted">Chỉ có ở bản bấm thử, không phải tính năng của sản phẩm.</p>
          <Button size="sm" disabled={!active} onClick={() => dispatch({ type: 'demoAddUsage', deviceId: device.id, minutes: 15 })}>
            Cộng 15 phút sử dụng
          </Button>
          <Button size="sm" disabled={!active} onClick={() => dispatch({ type: 'demoUseAllQuota', deviceId: device.id })}>
            Dùng hết quota hôm nay
          </Button>
          {!remote && (
            <>
              <Button
                size="sm"
                disabled={!active}
                onClick={() => dispatch({ type: 'demoSetNow', iso: `${dateOf(state.now)}T20:50:00` })}
              >
                Nhảy tới 20:50
              </Button>
              <Button
                size="sm"
                disabled={!active}
                onClick={() => dispatch({ type: 'demoSetNow', iso: `${dateOf(state.now)}T21:05:00` })}
              >
                Nhảy tới 21:05 (giờ ngủ)
              </Button>
            </>
          )}
          {onOpenApp && (
            <Button size="sm" disabled={!active} onClick={onOpenApp}>
              {appLabel ?? 'Mở Trò chơi A (bị chặn)'}
            </Button>
          )}
          {onOpenSite && (
            <Button size="sm" disabled={!active} onClick={onOpenSite}>
              {siteLabel ?? 'Vào game-online.example'}
            </Button>
          )}
          <Button
            size="sm"
            disabled={!active}
            onClick={() => dispatch({ type: 'setDeviceOnline', deviceId: device.id, online: remote ? !remote.agentOnline : !online })}
          >
            {(remote ? remote.agentOnline : online) ? 'Cho máy trẻ ngoại tuyến' : 'Cho máy trẻ trực tuyến'}
          </Button>
          <p className="text-xs text-faint">
            Máy này: {device.name} · {deviceStatusLabel(device)}
          </p>
          <LinkButton to="/may-tre/ghep-noi" size="sm">
            Mở máy mới để ghép nối
          </LinkButton>
          {remote ? (
            <p className="text-xs text-faint">
              Đang nối với máy chủ thật: số liệu là của máy chủ. “Ngoại tuyến” chỉ làm máy này ngừng báo về; sau ít phút máy chủ sẽ hiện máy là ngoại tuyến.
            </p>
          ) : (
            <>
              <hr className="border-line" />
              <Button size="sm" variant="ghost" onClick={() => dispatch({ type: 'reset' })}>
                Đặt lại dữ liệu mẫu
              </Button>
              <p className="text-xs text-faint">Tài khoản mẫu: an.me hoặc 0912 345 678, mật khẩu matkhau123.</p>
            </>
          )}
        </div>
      )}
    </div>
  )
}

function deviceStatusLabel(d: Device): string {
  switch (d.status) {
    case 'online':
      return 'trực tuyến'
    case 'offline':
      return 'ngoại tuyến'
    case 'uninstalled':
      return 'đã gỡ app'
    case 'revoked':
      return 'đã thu hồi đồng thuận'
    case 'pending':
      return 'chờ ghép nối'
  }
}
