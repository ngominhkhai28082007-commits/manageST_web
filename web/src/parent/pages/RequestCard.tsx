import { Ban, X } from 'lucide-react'
import { useState } from 'react'
import { Avatar } from '../../components/ui/Avatar.tsx'
import { Badge } from '../../components/ui/Badge.tsx'
import { Button } from '../../components/ui/Button.tsx'
import { Card } from '../../components/ui/Card.tsx'
import { CommandProgress } from '../../components/ui/CommandProgress.tsx'
import { TextField } from '../../components/ui/TextField.tsx'
import { isDeviceActive } from '../../data/selectors.ts'
import type { ChildRequest } from '../../data/types.ts'
import { digitsOnly, validateGrantMinutes } from '../../data/validation.ts'
import { useStore } from '../../data/useStore.ts'
import { cn } from '../../lib/cn.ts'
import { formatWhen } from '../../lib/time.ts'
import { describeAsk, describeOutcome, KIND_INFO } from '../requestInfo.ts'

function useRequestContext(r: ChildRequest) {
  const { state, dispatch } = useStore()
  const childName = state.children.find((c) => c.id === r.childId)?.name ?? 'Trẻ'
  const device = state.devices.find((d) => d.id === r.deviceId)
  const appName = state.policies[r.childId]?.apps.find((a) => a.id === r.appId)?.name ?? 'ứng dụng'
  return { state, dispatch, childName, device, appName }
}

function CardHeader({ r }: { r: ChildRequest }) {
  const { state } = useStore()
  const info = KIND_INFO[r.kind]
  return (
    <div className="flex items-center justify-between gap-3">
      <span className={cn('inline-flex h-[26px] items-center gap-1.5 rounded-full px-2.5 text-xs font-semibold', info.chip)}>
        <info.icon className="size-3.5" aria-hidden />
        {info.label}
      </span>
      <time className="text-xs text-faint">{formatWhen(r.status === 'pending' ? r.createdAt : (r.decidedAt ?? r.createdAt), state.now)}</time>
    </div>
  )
}

type PendingProps = {
  request: ChildRequest
  /** Báo cho trang biết vừa xử lý xong để hiện dòng thông báo. */
  onDone: (text: string) => void
}

/** Thẻ yêu cầu đang chờ. Yêu cầu thu hồi đồng thuận chỉ có nút "Xác nhận thu hồi": phụ huynh không có quyền từ chối (Quy định 4). */
export function PendingRequestCard({ request: r, onDone }: PendingProps) {
  const { dispatch, childName, device, appName } = useRequestContext(r)
  const [message, setMessage] = useState('')
  const [editing, setEditing] = useState(false)
  const [minutesText, setMinutesText] = useState(String(r.minutes ?? ''))

  const isRevoke = r.kind === 'revoke'
  const needsMinutes = r.kind === 'time' || r.kind === 'app'
  const minutesError = needsMinutes ? validateGrantMinutes(minutesText) : null
  const deviceProblem =
    device && isDeviceActive(device) ? null : 'Máy này đã gỡ app hoặc đã thu hồi đồng thuận nên không gửi lệnh được.'
  const approveLabel = needsMinutes ? (minutesError ? 'Duyệt' : `Duyệt ${Number(minutesText)} phút`) : 'Duyệt'

  const approve = () => {
    dispatch({
      type: 'approveRequest',
      requestId: r.id,
      minutes: needsMinutes ? Number(minutesText) : 0,
      ...(message.trim() ? { message: message.trim() } : {}),
    })
    onDone(`Đã duyệt yêu cầu của ${childName}. Theo dõi lệnh ở tab "Đã xử lý".`)
  }
  const reject = () => {
    dispatch({ type: 'rejectRequest', requestId: r.id, ...(message.trim() ? { message: message.trim() } : {}) })
    onDone(`Đã từ chối yêu cầu của ${childName}.`)
  }

  return (
    <Card className="flex flex-col gap-3">
      <CardHeader r={r} />
      <div className="flex flex-wrap items-center gap-x-4 gap-y-3">
        <Avatar name={childName} />
        <div className="flex min-w-[280px] flex-1 flex-col gap-0.5">
          <b className="text-base font-semibold">{describeAsk(r, childName, appName)}</b>
          <span className="text-[13px] text-muted">
            {device?.name ?? 'Máy đã xóa'}
            {r.kind === 'revoke' ? (r.note ? ` · Lời nhắn: ${r.note}` : '') : r.reason ? ` · Lý do: ${r.reason}` : ''}
          </span>

          {isRevoke ? (
            <span className="mt-1.5 text-xs text-faint">Khi xác nhận: app ngừng ghi ngay trên máy này.</span>
          ) : (
            <input
              type="text"
              value={message}
              onChange={(e) => setMessage(e.target.value)}
              maxLength={120}
              placeholder="Nhắn cho trẻ (không bắt buộc)"
              aria-label={`Lời nhắn cho ${childName}`}
              className="mt-2 h-10 w-full max-w-[420px] rounded-control border border-axis bg-surface px-3 text-[13px] placeholder:text-faint focus:border-primary"
            />
          )}
        </div>

        <div className="flex flex-wrap gap-2">
          {isRevoke ? (
            <Button variant="primary" onClick={() => {
              dispatch({ type: 'confirmRevoke', requestId: r.id })
              onDone(`Đã xác nhận thu hồi đồng thuận. App trên máy của ${childName} đã ngừng ghi dữ liệu.`)
            }}>
              Xác nhận thu hồi
            </Button>
          ) : (
            <>
              <Button onClick={reject}>Từ chối</Button>
              {needsMinutes && (
                <Button aria-expanded={editing} onClick={() => setEditing((v) => !v)}>
                  Đổi số phút
                </Button>
              )}
              <Button variant="primary" disabled={deviceProblem !== null || minutesError !== null} onClick={approve}>
                {approveLabel}
              </Button>
            </>
          )}
        </div>
      </div>

      {editing && needsMinutes && (
        <div className="ml-[60px]">
          <TextField
            label="Số phút cho phép"
            inputMode="numeric"
            autoFocus
            value={minutesText}
            onChange={(e) => setMinutesText(digitsOnly(e.target.value))}
            error={minutesError ?? undefined}
            className="max-w-[200px]"
          />
        </div>
      )}
      {!isRevoke && deviceProblem && <p className="ml-[60px] text-xs font-semibold text-danger">{deviceProblem}</p>}
    </Card>
  )
}

/** Thẻ yêu cầu đã xử lý: kết quả, và với yêu cầu đã duyệt thì thêm tiến trình lệnh xuống máy trẻ. */
export function HandledRequestCard({ request: r }: { request: ChildRequest }) {
  const { state, dispatch, childName, device, appName } = useRequestContext(r)
  const command = state.commands.find((c) => c.id === r.commandId)
  const parentSide = r.status === 'approved' || r.status === 'confirmed'

  return (
    <Card className="flex flex-col gap-3">
      <CardHeader r={r} />
      <div className="flex flex-wrap items-center gap-x-6 gap-y-3">
        <div className="flex min-w-[240px] flex-1 flex-col gap-0.5">
          <b className="text-base font-semibold">{describeOutcome(r, childName, appName)}</b>
          <span className="text-[13px] text-muted">
            {device?.name ?? 'Máy đã xóa'}
            {r.reason ? ` · Lý do: ${r.reason}` : ''}
          </span>
        </div>

        <div className="min-w-0 flex-[1_1_100%] sm:min-w-[300px] sm:flex-[0_1_420px]">
          {parentSide && command ? (
            <CommandProgress
              command={command}
              deviceOffline={device?.status === 'offline'}
              deviceLastSeen={device?.lastSeen ? formatWhen(device.lastSeen, state.now) : undefined}
              onCancel={() => dispatch({ type: 'cancelCommand', commandId: command.id })}
              onRetry={() => dispatch({ type: 'retryCommand', commandId: command.id })}
            />
          ) : r.status === 'rejected' ? (
            <p className="flex items-center gap-2.5 text-sm text-muted">
              <span className="grid size-6 shrink-0 place-items-center rounded-full bg-danger-soft text-danger">
                <X className="size-3" strokeWidth={3} aria-hidden />
              </span>
              {r.parentMessage ? `Bố mẹ nhắn: ${r.parentMessage}` : 'Bạn đã từ chối yêu cầu này.'}
            </p>
          ) : r.status === 'cancelled' ? (
            <p className="flex items-center gap-2.5 text-sm text-muted">
              <Ban className="size-4 shrink-0" aria-hidden />
              Yêu cầu không còn hiệu lực.
            </p>
          ) : (
            <Badge tone="neutral">Không có lệnh nào được gửi</Badge>
          )}
        </div>
      </div>
      {r.parentMessage && parentSide && <p className="text-xs text-faint">Bố mẹ nhắn: {r.parentMessage}</p>}
    </Card>
  )
}
