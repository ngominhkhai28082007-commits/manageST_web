import { CircleCheck, X } from 'lucide-react'
import { useState } from 'react'
import { Link } from 'react-router-dom'
import { Avatar } from '../../components/ui/Avatar.tsx'
import { Badge } from '../../components/ui/Badge.tsx'
import { Button } from '../../components/ui/Button.tsx'
import { Card } from '../../components/ui/Card.tsx'
import { CommandProgress } from '../../components/ui/CommandProgress.tsx'
import { EmptyState } from '../../components/ui/EmptyState.tsx'
import { isDeviceActive, pendingRequests } from '../../data/selectors.ts'
import type { ChildRequest, Command } from '../../data/types.ts'
import { validateGrantMinutes } from '../../data/validation.ts'
import { useStore } from '../../data/useStore.ts'
import { formatDuration, formatWhen } from '../../lib/time.ts'

/** Lệnh còn đang đi hoặc thất bại thì dòng yêu cầu vẫn ở lại để phụ huynh theo dõi. */
const isOpenCommand = (c: Command | undefined): boolean => c?.state === 'sent' || c?.state === 'received' || c?.state === 'failed'

export function RequestsCard({ childId }: { childId: string }) {
  const { state, dispatch } = useStore()
  // Những yêu cầu bạn vừa duyệt ở màn này: giữ lại dòng để thấy lệnh chạy xong ("Đã áp dụng") rồi mới tự bấm ẩn.
  const [touched, setTouched] = useState<string[]>([])

  const child = state.children.find((c) => c.id === childId)
  const childName = child?.name ?? 'Trẻ'
  const commandOf = (r: ChildRequest) => state.commands.find((c) => c.id === r.commandId)

  const timeRequests = state.requests.filter((r) => r.childId === childId && r.kind === 'time')
  const pending = timeRequests.filter((r) => r.status === 'pending').sort((a, b) => b.createdAt.localeCompare(a.createdAt))
  const approved = timeRequests
    .filter((r) => r.status === 'approved' && (touched.includes(r.id) || isOpenCommand(commandOf(r))))
    .sort((a, b) => (b.decidedAt ?? '').localeCompare(a.decidedAt ?? ''))
  const rows = [...pending, ...approved]

  // Yêu cầu khác (ứng dụng, trang web, thu hồi đồng thuận) xử lý ở màn Yêu cầu, nhưng không được giấu đi.
  const others = pendingRequests(state, childId).filter((r) => r.kind !== 'time')
  const hasRevoke = others.some((r) => r.kind === 'revoke')

  const approve = (r: ChildRequest) => {
    dispatch({ type: 'approveRequest', requestId: r.id, minutes: r.minutes ?? 0 })
    setTouched((ids) => [...ids, r.id])
  }

  return (
    <Card title="Yêu cầu xin thêm giờ" action={<ViewAll />} className="flex flex-col">
      {rows.length === 0 ? (
        <EmptyState icon={CircleCheck} title="Không có yêu cầu nào đang chờ">
          Khi {childName} xin thêm giờ, yêu cầu sẽ hiện ở đây để bạn duyệt.
        </EmptyState>
      ) : (
        <ul>
          {rows.map((r) => {
            const command = commandOf(r)
            const device = state.devices.find((d) => d.id === r.deviceId)
            const isPending = r.status === 'pending'
            const problem =
              device && isDeviceActive(device)
                ? validateGrantMinutes(String(r.minutes ?? ''))
                : 'Máy này đã gỡ app hoặc đã thu hồi đồng thuận nên không gửi lệnh được.'
            return (
              <li key={r.id} className="flex flex-col gap-3 border-t border-line py-3.5 first:border-t-0 first:pt-0">
                <div className="flex flex-wrap items-center gap-x-3.5 gap-y-2.5">
                  <Avatar name={childName} />
                  <div className="min-w-0 flex-[1_1_160px]">
                    <p className="text-[15px] font-semibold">
                      {childName} xin thêm {formatDuration(r.minutes ?? 0)}
                    </p>
                    <p className="text-[13px] text-muted">
                      Lý do: {r.reason || 'Không ghi lý do'} · {formatWhen(r.createdAt, state.now)}
                    </p>
                  </div>
                  {isPending ? (
                    <div className="ml-auto flex shrink-0 gap-2">
                      <Button size="sm" onClick={() => dispatch({ type: 'rejectRequest', requestId: r.id })}>
                        Từ chối
                      </Button>
                      <Button size="sm" variant="primary" disabled={problem !== null} onClick={() => approve(r)}>
                        Duyệt
                      </Button>
                    </div>
                  ) : (
                    <div className="flex shrink-0 items-center gap-1.5">
                      <Badge tone="accent">Đã duyệt +{r.grantedMinutes ?? r.minutes ?? 0} phút</Badge>
                      {command?.state === 'applied' && (
                        <Button
                          size="sm"
                          variant="ghost"
                          aria-label="Ẩn dòng này"
                          className="w-10 px-0"
                          onClick={() => setTouched((ids) => ids.filter((id) => id !== r.id))}
                        >
                          <X className="size-4" aria-hidden />
                        </Button>
                      )}
                    </div>
                  )}
                </div>

                {isPending && problem && <p className="pl-[58px] text-xs font-semibold text-danger">{problem}</p>}

                {command && (
                  <div className="pl-[58px]">
                    <CommandProgress
                      command={command}
                      deviceOffline={device?.status === 'offline'}
                      deviceLastSeen={device?.lastSeen ? formatWhen(device.lastSeen, state.now) : undefined}
                      onCancel={() => dispatch({ type: 'cancelCommand', commandId: command.id })}
                      onRetry={() => {
                        dispatch({ type: 'retryCommand', commandId: command.id })
                        // Gửi lại xong thì dòng vẫn ở lại cho tới khi thấy "Đã áp dụng".
                        setTouched((ids) => (ids.includes(r.id) ? ids : [...ids, r.id]))
                      }}
                    />
                  </div>
                )}
              </li>
            )
          })}
        </ul>
      )}

      {others.length > 0 && (
        <p className="mt-auto flex flex-wrap items-center gap-2 border-t border-line pt-3 text-[13px] text-muted">
          <Badge tone={hasRevoke ? 'warning' : 'neutral'}>
            {hasRevoke ? 'Có yêu cầu thu hồi đồng thuận' : `Còn ${others.length} yêu cầu khác`}
          </Badge>
          <Link to="/phu-huynh/yeu-cau" className="font-semibold text-primary underline underline-offset-4">
            Xem và xử lý
          </Link>
        </p>
      )}
    </Card>
  )
}

function ViewAll() {
  return (
    <Link to="/phu-huynh/yeu-cau" className="text-[13px] font-semibold text-primary underline underline-offset-4">
      Xem tất cả
    </Link>
  )
}
