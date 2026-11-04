import { Monitor, ShieldOff } from 'lucide-react'
import { useEffect, useRef, useState } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import { Button } from '../components/ui/Button.tsx'
import { Card } from '../components/ui/Card.tsx'
import { EmptyState } from '../components/ui/EmptyState.tsx'
import { activeReminder, getChildDashboard, isDeviceActive, lockInfo } from '../data/selectors.ts'
import { isScheduleActive } from '../data/schedule.ts'
import { useRemote } from '../data/remote/useRemote.ts'
import { useStore } from '../data/useStore.ts'
import { ChildWindow } from './ChildWindow.tsx'
import { DemoPanel } from './DemoPanel.tsx'
import { ReminderToast } from './ReminderToast.tsx'
import { Taskbar } from './Taskbar.tsx'
import { TimeUpScreen } from './TimeUpScreen.tsx'
import { TrayPopup } from './TrayPopup.tsx'
import { useChildDevice } from './useChildDevice.ts'
import { AppBlockedWindow } from './windows/AppBlockedWindow.tsx'
import { ChildPolicyWindow } from './windows/ChildPolicyWindow.tsx'
import { RequestStatusWindow } from './windows/RequestStatusWindow.tsx'
import { RequestTimeWindow } from './windows/RequestTimeWindow.tsx'
import { SiteBlockedWindow } from './windows/SiteBlockedWindow.tsx'
import { TransparencyView } from './windows/TransparencyView.tsx'

type Win = 'request' | 'status' | 'transparency' | 'policy' | 'app-blocked' | 'site-blocked'

/** Hai tình huống để trình bày, do Công cụ demo chọn: mở ứng dụng bị chặn, vào trang web bị chặn. */
const DEMO_APP = 'app-game-a'
const DEMO_SITE = 'game-online.example'

/** Màn hình Windows giả của trẻ: nền, thanh tác vụ có đồng hồ ở khay, và các cửa sổ mở từ khay. */
export default function ChildDesktop() {
  const link = useChildDevice()
  const remote = useRemote()
  const navigate = useNavigate()
  const { state, dispatch } = useStore()
  const [trayOpen, setTrayOpen] = useState(true)
  const [win, setWin] = useState<Win | null>(null)
  const [dismissedReminder, setDismissedReminder] = useState<string | null>(null)
  const trayRef = useRef<HTMLButtonElement>(null)

  // Đóng cửa sổ thì trả focus về biểu tượng ở khay. Nút đã bấm nằm trong popup, mà popup đã biến mất lúc mở cửa sổ
  // nên trình duyệt không còn chỗ nào để trả focus về.
  const wasOpen = useRef(false)
  useEffect(() => {
    if (wasOpen.current && win === null) trayRef.current?.focus()
    wasOpen.current = win !== null
  }, [win])

  if (!link && remote) {
    return (
      <main className="grid min-h-screen place-items-center bg-desk p-6">
        <Card className="w-[480px]">
          <EmptyState
            icon={Monitor}
            title="Máy này chưa ghép nối"
            action={
              <div className="flex gap-2">
                <Link to="/may-tre/ghep-noi" className="inline-flex h-11 items-center rounded-control bg-primary px-[18px] text-sm font-semibold text-white">
                  Nhập mã ghép nối
                </Link>
                <Link to="/" className="inline-flex h-11 items-center rounded-control border border-axis bg-surface px-[18px] text-sm font-semibold">
                  Về trang đầu
                </Link>
              </div>
            }
          >
            Giờ Xanh chỉ hoạt động khi cả bố mẹ và bạn cùng đồng ý. Nhờ bố mẹ tạo mã ghép nối, rồi nhập mã ở đây.
          </EmptyState>
        </Card>
      </main>
    )
  }

  if (!link) {
    return (
      <main className="grid min-h-screen place-items-center bg-desk p-6">
        <Card className="w-[480px]">
          <EmptyState
            icon={Monitor}
            title="Máy này không còn trong dữ liệu"
            action={
              <div className="flex gap-2">
                <Button variant="primary" onClick={() => dispatch({ type: 'reset' })}>
                  Đặt lại dữ liệu mẫu
                </Button>
                <Link to="/" className="inline-flex h-11 items-center rounded-control border border-axis bg-surface px-[18px] text-sm font-semibold">
                  Về trang đầu
                </Link>
              </div>
            }
          >
            Bố mẹ đã gỡ máy này khỏi tài khoản. Bạn có thể đặt lại dữ liệu mẫu để thử lại từ đầu.
          </EmptyState>
        </Card>
      </main>
    )
  }

  const { device, child } = link
  const active = isDeviceActive(device)
  const pending = state.requests.find((r) => r.deviceId === device.id && r.kind === 'time' && r.status === 'pending')

  // Máy đang hoạt động thì xét khóa máy và lời nhắc. Máy đã gỡ app, thu hồi hoặc chưa ghép nối thì app không chạy.
  const lock = active ? lockInfo(state, child.id) : null
  const reminder = active ? activeReminder(state, child.id) : null
  const reminderKey = reminder ? (reminder.kind === 'lock' ? `lock-${reminder.at}` : 'quota') : null
  const dash = getChildDashboard(state, child.id)
  // Máy chủ thật không có "Trò chơi A" sẵn: Công cụ demo dùng ứng dụng bị chặn / giới hạn và tên miền chặn đầu tiên trong chính sách.
  const policy = state.policies[child.id]
  const demoApp = remote ? policy?.apps.find((a) => a.rule !== 'allow') : policy?.apps.find((a) => a.id === DEMO_APP)
  const demoSite = remote ? (policy?.domainMode === 'blocklist' ? policy.domains[0] : undefined) : DEMO_SITE
  const lockingSchedule = state.policies[child.id]?.schedules.find((s) => s.kind === 'lock' && isScheduleActive(s, state.now))

  // Mở một cửa sổ thì đóng popup khay (giống Windows: bấm vào việc gì thì flyout biến đi).
  const open = (w: Win) => {
    setTrayOpen(false)
    setWin(w)
  }

  return (
    <div className="relative min-h-screen overflow-hidden bg-desk">
      <DemoPanel
        device={device}
        onOpenApp={demoApp ? () => open('app-blocked') : undefined}
        appLabel={demoApp ? `Mở ${demoApp.name}` : undefined}
        onOpenSite={demoSite ? () => open('site-blocked') : undefined}
        siteLabel={demoSite ? `Vào ${demoSite}` : undefined}
      />

      <main className="grid min-h-screen place-items-center px-6 pb-[52px] text-center">
        {active ? (
          <div className="flex max-w-md flex-col items-center gap-2 text-muted">
            <h1 className="text-xl font-bold text-ink">{device.name}</h1>
            <p className="text-sm">Bấm biểu tượng đồng hồ ở góc dưới bên phải để xem giờ còn lại của {child.name}.</p>
          </div>
        ) : (
          <InactiveNotice
            status={device.status}
            deviceName={device.name}
            actionLabel={remote ? 'Ghép nối lại' : 'Đặt lại dữ liệu mẫu'}
            onAction={() => {
              if (!remote) {
                dispatch({ type: 'reset' })
                return
              }
              remote.forgetDevice()
              navigate('/may-tre/ghep-noi')
            }}
          />
        )}
      </main>

      {lock && (
        <TimeUpScreen
          lock={lock}
          now={state.now}
          used={dash.used}
          quota={dash.quota}
          scheduleName={lockingSchedule?.name}
          canRequest={lock.reason === 'quota'}
          hasPendingRequest={pending !== undefined}
          onRequestTime={() => open('request')}
          onOpenStatus={() => open('status')}
          onOpenTransparency={() => open('transparency')}
        />
      )}

      {!lock && reminder && reminderKey !== dismissedReminder && (
        <ReminderToast reminder={reminder} now={state.now} onDismiss={() => setDismissedReminder(reminderKey)} onOpenPolicy={() => open('policy')} />
      )}

      {trayOpen && active && (
        <TrayPopup
          childId={child.id}
          device={device}
          pending={pending}
          trayRef={trayRef}
          onClose={() => setTrayOpen(false)}
          onRequestTime={() => open('request')}
          onOpenStatus={() => open('status')}
          onOpenTransparency={() => open('transparency')}
          onOpenPolicy={() => open('policy')}
        />
      )}

      <Taskbar now={state.now} showTray={active} trayOpen={trayOpen} onToggleTray={() => setTrayOpen((v) => !v)} trayRef={trayRef} />

      {win === 'request' && <RequestTimeWindow deviceId={device.id} onClose={() => setWin(null)} onSent={() => setWin('status')} />}
      {win === 'status' && <RequestStatusWindow deviceId={device.id} onClose={() => setWin(null)} onRequestAgain={() => setWin('request')} />}
      {win === 'transparency' && (
        <ChildWindow title="Màn hình minh bạch" onClose={() => setWin(null)} width={1000}>
          <div className="bg-canvas p-6">
            <TransparencyView childId={child.id} onOpenPolicy={() => setWin('policy')} />
          </div>
        </ChildWindow>
      )}
      {win === 'policy' && <ChildPolicyWindow device={device} onClose={() => setWin(null)} />}
      {win === 'app-blocked' && demoApp && <AppBlockedWindow device={device} appId={demoApp.id} onClose={() => setWin(null)} onOpenPolicy={() => setWin('policy')} />}
      {win === 'site-blocked' && demoSite && <SiteBlockedWindow device={device} domain={demoSite} onClose={() => setWin(null)} onOpenPolicy={() => setWin('policy')} />}
    </div>
  )
}

function InactiveNotice({
  status,
  deviceName,
  actionLabel,
  onAction,
}: {
  status: string
  deviceName: string
  actionLabel: string
  onAction: () => void
}) {
  const text =
    status === 'uninstalled'
      ? { title: 'Giờ Xanh đã được gỡ khỏi máy này', body: 'App đã ngừng ghi dữ liệu và biểu tượng đồng hồ đã biến khỏi khay hệ thống. Bố mẹ được báo là máy đã gỡ app.' }
      : status === 'revoked'
        ? { title: 'Đã thu hồi đồng thuận', body: 'Bố mẹ đã xác nhận thu hồi. Giờ Xanh đã ngừng ghi dữ liệu trên máy này. Dữ liệu cũ tự xóa sau tối đa 90 ngày.' }
        : { title: 'Máy này chưa ghép nối', body: 'Giờ Xanh chưa hoạt động trên máy này. Cần cả bố mẹ và bạn cùng đồng ý trước.' }
  return (
    <div className="flex max-w-md flex-col items-center gap-3">
      <span className="grid size-16 place-items-center rounded-full bg-surface text-muted shadow-float">
        <ShieldOff className="size-8" aria-hidden />
      </span>
      <h1 className="text-2xl font-bold text-ink">{text.title}</h1>
      <p className="text-sm text-muted">{deviceName}</p>
      <p className="text-sm text-muted">{text.body}</p>
      <div className="mt-1 flex gap-2">
        <Button variant="primary" onClick={onAction}>
          {actionLabel}
        </Button>
        {status === 'pending' && (
          <Link to="/may-tre/ghep-noi" className="inline-flex h-11 items-center rounded-control border border-axis bg-surface px-[18px] text-sm font-semibold">
            Nhập mã ghép nối
          </Link>
        )}
      </div>
    </div>
  )
}
