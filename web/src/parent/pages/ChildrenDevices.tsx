import { CircleCheck, Clock, Coffee, Laptop, Lock, LockOpen, Monitor, Plus, Trash2, X } from 'lucide-react'
import { useState } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import { Avatar } from '../../components/ui/Avatar.tsx'
import { Badge } from '../../components/ui/Badge.tsx'
import type { BadgeTone } from '../../components/ui/Badge.tsx'
import { Button } from '../../components/ui/Button.tsx'
import { Card } from '../../components/ui/Card.tsx'
import { CommandProgress } from '../../components/ui/CommandProgress.tsx'
import { Dialog } from '../../components/ui/Dialog.tsx'
import { LinkButton } from '../../components/ui/LinkButton.tsx'
import { ProgressBar } from '../../components/ui/ProgressBar.tsx'
import { RETENTION_DAYS } from '../../content/policy.ts'
import { getChildDashboard } from '../../data/selectors.ts'
import type { Child, Device, DeviceStatus } from '../../data/types.ts'
import { useStore } from '../../data/useStore.ts'
import { cn } from '../../lib/cn.ts'
import { dateOf, formatClock, formatDate, formatDuration, formatShortHours, formatWhen } from '../../lib/time.ts'
import { Topbar } from '../Topbar.tsx'
import { DeleteDataDialog } from './DeleteDataDialog.tsx'
import { EditChildDialog } from './EditChildDialog.tsx'

const AVATAR_TONES = ['pink', 'yellow', 'blue'] as const

/** Câu hiện trong lúc lệnh khẩn đang tới máy. */
const URGENT_TEXT: Record<string, string> = {
  'lock-now': 'Đang gửi lệnh khóa',
  unlock: 'Đang gửi lệnh mở khóa',
  pause: 'Đang gửi lệnh tạm nghỉ 2 giờ',
  resume: 'Đang gửi lệnh kết thúc tạm nghỉ',
}

const STATUS: Record<DeviceStatus, { tone: BadgeTone; label: string; dot: boolean; tile: string }> = {
  online: { tone: 'accent', label: 'Đang kết nối', dot: true, tile: 'bg-accent-soft text-accent' },
  offline: { tone: 'warning', label: 'Ngoại tuyến', dot: true, tile: 'bg-warning-soft text-warning' },
  pending: { tone: 'warning', label: 'Chờ trẻ đồng ý', dot: false, tile: 'bg-yellow-soft text-yellow-ink' },
  uninstalled: { tone: 'neutral', label: 'Đã gỡ app', dot: false, tile: 'bg-gray-soft text-muted' },
  revoked: { tone: 'neutral', label: 'Đã thu hồi', dot: false, tile: 'bg-gray-soft text-muted' },
}

const ROW = 'grid min-w-[880px] grid-cols-[minmax(0,1.3fr)_100px_minmax(0,1.4fr)_minmax(0,1.4fr)_350px] items-center gap-3'

export default function ChildrenDevices() {
  const { state } = useStore()
  // Trẻ vừa bị xóa dữ liệu ở màn này: giữ thanh "đã xóa xong" cho tới khi bấm ẩn.
  const [justDeleted, setJustDeleted] = useState<string[]>([])

  return (
    <>
      <Topbar
        title="Trẻ em và thiết bị"
        actions={
          <LinkButton to="/phu-huynh/them-thiet-bi" variant="primary" icon={Plus}>
            Thêm thiết bị
          </LinkButton>
        }
      />

      {state.children.map((child, i) => (
        <ChildCard
          key={child.id}
          child={child}
          tone={AVATAR_TONES[i % AVATAR_TONES.length]!}
          showDone={justDeleted.includes(child.id)}
          onDeleted={() => setJustDeleted((ids) => [...ids.filter((id) => id !== child.id), child.id])}
          onDismissDone={() => setJustDeleted((ids) => ids.filter((id) => id !== child.id))}
        />
      ))}

      <Link
        to="/phu-huynh/them-thiet-bi?tre=moi"
        className="flex h-[76px] items-center justify-center gap-2 rounded-card border-2 border-dashed border-axis text-[15px] font-semibold text-muted transition-[background-color,transform,border-color] duration-150 ease-out-strong hover:border-primary hover:bg-primary-soft active:scale-[0.99]"
      >
        <Plus className="size-[18px]" aria-hidden />
        Thêm trẻ
      </Link>
    </>
  )
}

type CardProps = {
  child: Child
  tone: (typeof AVATAR_TONES)[number]
  showDone: boolean
  onDeleted: () => void
  onDismissDone: () => void
}

function ChildCard({ child, tone, showDone, onDeleted, onDismissDone }: CardProps) {
  const { state, dispatch } = useStore()
  const navigate = useNavigate()
  const [editing, setEditing] = useState(false)
  const [confirmingDelete, setConfirmingDelete] = useState(false)
  const [removing, setRemoving] = useState<Device | null>(null)
  const [locking, setLocking] = useState<Device | null>(null)
  const [pausing, setPausing] = useState<Device | null>(null)

  const devices = state.devices.filter((d) => d.childId === child.id)
  const dash = getChildDashboard(state, child.id)
  const hasData = (state.usage[child.id] ?? []).length > 0
  const thisYear = Number(dateOf(state.now).slice(0, 4))

  const deletion = state.deletions.filter((d) => d.childId === child.id).at(-1)
  const deletionCommand = deletion?.commandId ? state.commands.find((c) => c.id === deletion.commandId) : undefined
  const inFlight = deletionCommand?.state === 'sent' || deletionCommand?.state === 'received'
  const deletionDevice = deletionCommand ? state.devices.find((d) => d.id === deletionCommand.deviceId) : undefined

  // Lệnh khẩn (khóa, mở khóa, tạm nghỉ) mới nhất còn đang trên đường tới máy: hiện tiến trình để phụ huynh biết máy đã nhận chưa.
  const deviceIds = new Set(devices.map((d) => d.id))
  const urgent = state.commands.filter((c) => deviceIds.has(c.deviceId) && c.kind in URGENT_TEXT).at(-1)
  const urgentInFlight = urgent?.state === 'sent' || urgent?.state === 'received'
  const urgentDevice = urgent ? state.devices.find((d) => d.id === urgent.deviceId) : undefined

  const seeOverview = () => {
    dispatch({ type: 'selectChild', childId: child.id })
    navigate('/phu-huynh/tong-quan')
  }

  return (
    <Card className="flex flex-col gap-4">
      <div className="flex flex-wrap items-center gap-x-4 gap-y-3">
        <Avatar name={child.name} size="lg" tone={tone} />
        <div className="min-w-[200px] flex-1">
          <h2 className="text-xl font-bold">{child.name}</h2>
          <span className="text-[13px] text-muted">
            Sinh năm {child.birthYear} · {devices.length} thiết bị
          </span>
        </div>
        <div className="min-w-[180px] max-w-[230px] flex-[0_1_230px]">
          {hasData ? (
            <>
              <div className="mb-1.5 flex justify-between text-xs text-muted">
                <span>Hôm nay</span>
                <b className="text-ink tabular-nums">
                  {formatShortHours(dash.used)} / {formatShortHours(dash.quota)}
                </b>
              </div>
              <ProgressBar label={`${child.name} đã dùng ${formatDuration(dash.used)} trên quota ${formatDuration(dash.quota)}`} value={dash.used} max={dash.quota} />
            </>
          ) : (
            <span className="text-xs text-muted">Chưa có dữ liệu{devices.some((d) => d.status === 'pending') ? ' · máy chưa ghép nối' : ''}</span>
          )}
        </div>
        <div className="flex gap-2">
          <Button size="sm" onClick={seeOverview}>
            Xem tổng quan
          </Button>
          <Button size="sm" onClick={() => setEditing(true)}>
            Sửa
          </Button>
        </div>
      </div>

      {inFlight && deletionCommand && (
        <div role="status" className="flex flex-wrap items-center gap-x-6 gap-y-3 rounded-xl bg-warning-soft px-[18px] py-4">
          <div className="min-w-[230px] flex-1">
            <b className="flex items-center gap-2.5 text-sm text-warning">
              <span className="size-4 animate-spin rounded-full border-[2.5px] border-warning/25 border-t-warning" aria-hidden />
              Đang xóa dữ liệu của {child.name}
            </b>
            <span className="mt-0.5 block text-xs text-warning">Máy chủ đã xóa. Máy của trẻ sẽ xóa khi nhận lệnh.</span>
          </div>
          <div className="min-w-0 flex-[1_1_100%] sm:min-w-[300px] sm:flex-[0_1_400px]">
            <CommandProgress
              command={deletionCommand}
              deviceOffline={deletionDevice?.status === 'offline'}
              deviceLastSeen={deletionDevice?.lastSeen ? formatWhen(deletionDevice.lastSeen, state.now) : undefined}
              onCancel={() => dispatch({ type: 'cancelCommand', commandId: deletionCommand.id })}
            />
          </div>
        </div>
      )}
      {deletionCommand?.state === 'failed' && (
        <div role="alert" className="flex flex-wrap items-center gap-x-6 gap-y-3 rounded-xl bg-danger-soft px-[18px] py-4">
          <b className="flex-1 text-sm text-danger">Máy của {child.name} chưa xóa được dữ liệu. Dữ liệu trên máy chủ đã xóa.</b>
          <CommandProgress
            command={deletionCommand}
            onRetry={() => dispatch({ type: 'retryCommand', commandId: deletionCommand.id })}
          />
        </div>
      )}
      {showDone && !inFlight && deletionCommand?.state !== 'failed' && deletion && (
        <div role="status" className="flex items-center gap-3 rounded-xl bg-accent-soft px-[18px] py-3.5 text-sm font-medium text-accent">
          <CircleCheck className="size-5 shrink-0" aria-hidden />
          <span className="flex-1">
            {deletionCommand?.state === 'applied'
              ? `Đã xóa xong dữ liệu của ${child.name} trên máy chủ và trên máy của trẻ.`
              : deletionCommand?.state === 'cancelled'
                ? `Đã xóa dữ liệu của ${child.name} trên máy chủ. Lệnh xóa trên máy của trẻ đã bị hủy.`
                : `Đã xóa dữ liệu của ${child.name} trên máy chủ.`}
          </span>
          <Button size="sm" variant="ghost" aria-label="Ẩn thông báo" className="w-10 px-0" onClick={onDismissDone}>
            <X className="size-4" aria-hidden />
          </Button>
        </div>
      )}

      <div role="table" aria-label={`Thiết bị của ${child.name}`} className="relative max-lg:overflow-x-auto">
        <div role="row" className={cn(ROW, 'pb-2 text-xs font-semibold text-faint')}>
          <span role="columnheader">Thiết bị</span>
          <span role="columnheader">Hệ điều hành</span>
          <span role="columnheader">Trạng thái</span>
          <span role="columnheader">Đồng thuận</span>
          <span role="columnheader" />
        </div>
        {devices.length === 0 && <p className="border-t border-line py-4 text-sm text-muted">{child.name} chưa có thiết bị nào.</p>}
        {devices.map((d) => (
          <DeviceRow
            key={d.id}
            device={d}
            now={state.now}
            busy={urgentInFlight && urgent?.deviceId === d.id}
            onRemove={() => setRemoving(d)}
            onLock={() => setLocking(d)}
            onUnlock={() => dispatch({ type: 'unlockDevice', deviceId: d.id })}
            onPause={() => setPausing(d)}
            onResume={() => dispatch({ type: 'resumeDevice', deviceId: d.id })}
          />
        ))}
      </div>

      {urgentInFlight && urgent && (
        <div role="status" className="flex flex-wrap items-center gap-x-6 gap-y-3 rounded-xl bg-gray-soft px-[18px] py-4">
          <b className="min-w-[230px] flex-1 text-sm">
            {URGENT_TEXT[urgent.kind]} tới “{urgentDevice?.name}”
          </b>
          <div className="min-w-0 flex-[1_1_100%] sm:min-w-[300px] sm:flex-[0_1_400px]">
            <CommandProgress
              command={urgent}
              deviceOffline={urgentDevice?.status === 'offline'}
              deviceLastSeen={urgentDevice?.lastSeen ? formatWhen(urgentDevice.lastSeen, state.now) : undefined}
              onCancel={() => dispatch({ type: 'cancelCommand', commandId: urgent.id })}
            />
          </div>
        </div>
      )}

      <div className="flex flex-wrap items-center justify-between gap-x-4 gap-y-2.5 border-t border-line pt-3.5">
        <span className="text-[13px] text-muted">
          {hasData
            ? `Dữ liệu dùng máy được lưu ${RETENTION_DAYS} ngày rồi tự xóa.`
            : inFlight
              ? 'Đang chờ máy của trẻ xóa dữ liệu của máy đó.'
              : 'Chưa có dữ liệu để xóa.'}
        </span>
        <Button
          size="sm"
          icon={Trash2}
          disabled={!hasData || inFlight}
          className={cn(hasData && !inFlight && 'border-danger-solid/40 text-danger hover:border-danger-solid hover:bg-danger-soft')}
          onClick={() => setConfirmingDelete(true)}
        >
          {inFlight ? 'Đang xóa dữ liệu...' : 'Xóa toàn bộ dữ liệu'}
        </Button>
      </div>

      {editing && (
        <EditChildDialog
          child={child}
          currentYear={thisYear}
          onClose={() => setEditing(false)}
          onSave={(name, birthYear) => {
            dispatch({ type: 'updateChild', childId: child.id, name, birthYear })
            setEditing(false)
          }}
        />
      )}
      {confirmingDelete && (
        <DeleteDataDialog
          childName={child.name}
          onClose={() => setConfirmingDelete(false)}
          onConfirm={() => {
            dispatch({ type: 'deleteChildData', childId: child.id })
            onDeleted()
            setConfirmingDelete(false)
          }}
        />
      )}
      <Dialog
        open={locking !== null}
        onClose={() => setLocking(null)}
        title={`Khóa “${locking?.name}” ngay?`}
        footer={
          <>
            <Button onClick={() => setLocking(null)}>Để sau</Button>
            <Button
              variant="primary"
              icon={Lock}
              onClick={() => {
                if (locking) dispatch({ type: 'lockDevice', deviceId: locking.id })
                setLocking(null)
              }}
            >
              Khóa ngay
            </Button>
          </>
        }
      >
        Máy khóa trong vài giây và giữ nguyên cho tới khi bạn bấm “Mở khóa”. {child.name} sẽ thấy lý do trên máy, và thấy việc khóa này trong
        Màn hình minh bạch.
      </Dialog>
      <Dialog
        open={pausing !== null}
        onClose={() => setPausing(null)}
        title={`Cho “${pausing?.name}” tạm nghỉ 2 giờ?`}
        footer={
          <>
            <Button onClick={() => setPausing(null)}>Để sau</Button>
            <Button
              variant="primary"
              icon={Coffee}
              onClick={() => {
                if (pausing) dispatch({ type: 'pauseDevice', deviceId: pausing.id })
                setPausing(null)
              }}
            >
              Tạm nghỉ 2 giờ
            </Button>
          </>
        }
      >
        Trong 2 giờ, máy không tính quota, giờ khóa và giới hạn ứng dụng. Ứng dụng và trang web bị chặn vẫn bị chặn, và thời gian dùng vẫn được ghi.
        Hết 2 giờ máy tự tính lại như cũ; bạn kết thúc sớm được. {child.name} sẽ thấy thông báo trên máy và thấy việc này trong Màn hình minh bạch.
      </Dialog>
      <Dialog
        open={removing !== null}
        onClose={() => setRemoving(null)}
        title="Xóa máy này khỏi danh sách?"
        footer={
          <>
            <Button onClick={() => setRemoving(null)}>Giữ lại</Button>
            <Button
              variant="danger"
              onClick={() => {
                if (removing) dispatch({ type: 'removeDevice', deviceId: removing.id })
                setRemoving(null)
              }}
            >
              Xóa khỏi danh sách
            </Button>
          </>
        }
      >
        “{removing?.name}” đã {removing?.status === 'revoked' ? 'thu hồi đồng thuận' : 'gỡ app'}, nên không còn thu thập gì. Xóa khỏi danh sách chỉ dọn bảng này, không ảnh hưởng dữ liệu của {child.name}.
      </Dialog>
    </Card>
  )
}

type RowProps = {
  device: Device
  now: string
  /** Đang có lệnh khóa hoặc mở khóa chưa tới máy: không cho bấm chồng lệnh. */
  busy: boolean
  onRemove: () => void
  onLock: () => void
  onUnlock: () => void
  onPause: () => void
  onResume: () => void
}

function DeviceRow({ device: d, now, busy, onRemove, onLock, onUnlock, onPause, onResume }: RowProps) {
  const paused = d.pausedUntil !== undefined && d.pausedUntil > now ? d.pausedUntil : null
  const status = STATUS[d.status]
  const Icon = d.name.toLowerCase().includes('laptop') ? Laptop : Monitor
  const consent =
    d.consent.parentAt && d.consent.childAt
      ? `Cả hai đã đồng ý (${formatDate(d.consent.childAt)})`
      : d.consent.parentAt
        ? 'Phụ huynh đã đồng ý'
        : '—'
  const seenLabel =
    d.status === 'online' || d.status === 'offline'
      ? d.lastSeen
        ? formatWhen(d.lastSeen, now)
        : ''
      : d.status === 'uninstalled' || d.status === 'revoked'
        ? `${formatDate(d.lastSeen)} ${formatClock(d.lastSeen)}`
        : ''

  return (
    <div role="row" className={cn(ROW, 'border-t border-line py-3 text-sm')}>
      <div role="cell" className="flex min-w-0 items-center gap-2.5 font-semibold">
        <span className={cn('grid size-9 shrink-0 place-items-center rounded-control', status.tile)}>
          <Icon className="size-[18px]" aria-hidden />
        </span>
        <span className="truncate">{d.name}</span>
      </div>
      <span role="cell">{d.os}</span>
      <div role="cell" className="flex flex-wrap items-center gap-2.5">
        <Badge tone={status.tone} dot={status.dot}>
          {d.status === 'pending' && <Clock className="size-3.5" aria-hidden />}
          {status.label}
        </Badge>
        {d.parentLocked && (d.status === 'online' || d.status === 'offline') && (
          <Badge tone="warning">
            <Lock className="size-3.5" aria-hidden />
            Đang khóa
          </Badge>
        )}
        {paused && (d.status === 'online' || d.status === 'offline') && (
          <Badge tone="accent">
            <Coffee className="size-3.5" aria-hidden />
            Tạm nghỉ tới {formatClock(paused)}
          </Badge>
        )}
        {seenLabel && <span className="text-xs text-faint">{seenLabel}</span>}
      </div>
      <span role="cell" className={cn('text-[13px]', d.consent.parentAt ? 'text-muted' : 'text-faint')}>
        {consent}
      </span>
      <div role="cell" className="text-right">
        {d.status === 'pending' ? (
          <Link to={`/phu-huynh/them-thiet-bi?may=${d.id}`} className="text-[13px] font-semibold text-primary underline underline-offset-4">
            Xem mã ghép nối
          </Link>
        ) : d.status === 'uninstalled' || d.status === 'revoked' ? (
          <button type="button" onClick={onRemove} className="rounded-md text-[13px] font-semibold text-primary underline underline-offset-4">
            Xóa khỏi danh sách
          </button>
        ) : (
          <div className="flex items-center justify-end gap-3">
            {paused ? (
              <Button size="sm" disabled={busy} onClick={onResume}>
                Kết thúc tạm nghỉ
              </Button>
            ) : (
              <Button size="sm" icon={Coffee} disabled={busy} onClick={onPause}>
                Tạm nghỉ 2 giờ
              </Button>
            )}
            {d.parentLocked ? (
              <Button size="sm" icon={LockOpen} disabled={busy} onClick={onUnlock}>
                Mở khóa
              </Button>
            ) : (
              <Button size="sm" icon={Lock} disabled={busy} onClick={onLock}>
                Khóa ngay
              </Button>
            )}
            <Link to="/phu-huynh/chinh-sach" className="text-[13px] font-semibold whitespace-nowrap text-primary underline underline-offset-4">
              Chi tiết
            </Link>
          </div>
        )}
      </div>
    </div>
  )
}
