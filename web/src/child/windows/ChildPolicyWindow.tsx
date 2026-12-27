import { Check, X } from 'lucide-react'
import { useState } from 'react'
import type { ReactNode } from 'react'
import { Button } from '../../components/ui/Button.tsx'
import { Dialog } from '../../components/ui/Dialog.tsx'
import {
  CHILD_RIGHTS_FOR_CHILD,
  COLLECTED,
  NOT_COLLECTED,
  POLICY_UPDATED,
  POLICY_VERSION,
  STOP_FOR_CHILD,
} from '../../content/policy.ts'
import { isDeviceActive } from '../../data/selectors.ts'
import type { Device } from '../../data/types.ts'
import { useStore } from '../../data/useStore.ts'
import { formatClock, formatDate } from '../../lib/time.ts'
import { ChildWindow } from '../ChildWindow.tsx'
import { ParentUninstallForm } from './ParentUninstallForm.tsx'

type Props = {
  device: Device
  onClose: () => void
  /** Chỉ đọc (lúc đang xem chính sách để quyết định đồng ý): không hiện các nút dừng. */
  readOnly?: boolean
}

type Confirm = 'revoke' | 'uninstall' | 'parent' | null

/**
 * Chính sách nhìn từ phía trẻ. Đây là cách trẻ dừng việc quản lý bất cứ lúc nào, không bị che giấu (Quy định 4):
 * gửi yêu cầu thu hồi (bố mẹ chỉ xác nhận, không từ chối được) hoặc tự gỡ app.
 */
export function ChildPolicyWindow({ device, onClose, readOnly = false }: Props) {
  const { state, dispatch } = useStore()
  const [confirm, setConfirm] = useState<Confirm>(null)
  const [note, setNote] = useState('')

  const pendingRevoke = state.requests.find((r) => r.deviceId === device.id && r.kind === 'revoke' && r.status === 'pending')
  const active = isDeviceActive(device)

  return (
    <ChildWindow title="Chính sách" onClose={onClose} width={720}>
      <div className="flex flex-col gap-4 bg-canvas p-7">
        <div>
          <h1 className="text-2xl font-bold tracking-tight">Quy tắc của app</h1>
          <p className="mt-1 text-[13px] text-muted">
            Bố mẹ cũng đọc đúng bản này. Bản {POLICY_VERSION}, cập nhật {POLICY_UPDATED}.
          </p>
        </div>

        <div className="grid grid-cols-2 gap-4">
          <Panel title="Bố mẹ thấy gì">
            {COLLECTED.map((c) => (
              <Row key={c.name} ok>
                {c.forChild}
              </Row>
            ))}
          </Panel>
          <Panel title="Bố mẹ không thấy gì">
            {NOT_COLLECTED.map((c) => (
              <Row key={c.name}>{c.forChild}</Row>
            ))}
          </Panel>
        </div>

        <Panel title="Quyền của bạn">
          <ul className="flex flex-col gap-1.5 text-sm text-muted">
            {CHILD_RIGHTS_FOR_CHILD.map((t) => (
              <li key={t} className="flex gap-2.5">
                <i className="mt-2 size-1.5 shrink-0 rounded-full bg-primary" aria-hidden />
                {t}
              </li>
            ))}
          </ul>
        </Panel>

        {!readOnly && (
          <Panel title="Bạn muốn dừng?">
            <div className="flex flex-col gap-1 text-sm text-muted">
              {STOP_FOR_CHILD.map((t) => (
                <p key={t}>{t}</p>
              ))}
            </div>
            {pendingRevoke ? (
              <p role="status" className="mt-3 rounded-control bg-warning-soft px-3.5 py-3 text-sm font-medium text-warning">
                Bạn đã gửi yêu cầu thu hồi. Đang chờ bố mẹ xác nhận. Khi bố mẹ xác nhận, app sẽ ngừng ghi ngay.
              </p>
            ) : (
              <div className="mt-3 flex flex-wrap gap-2.5">
                <Button disabled={!active} onClick={() => setConfirm('revoke')}>
                  Gửi yêu cầu thu hồi
                </Button>
                <Button variant="danger" disabled={!active} onClick={() => setConfirm('uninstall')}>
                  Gỡ app
                </Button>
              </div>
            )}
            {active && (
              <button
                type="button"
                onClick={() => setConfirm('parent')}
                className="mt-3 rounded-md text-[13px] font-semibold text-primary underline underline-offset-4"
              >
                Bố mẹ gỡ app bằng mật khẩu
              </button>
            )}
          </Panel>
        )}

        <p className="text-xs text-faint">
          {device.consent.childAt
            ? `Bạn đã đồng ý lúc ${formatClock(device.consent.childAt)}, ${formatDate(device.consent.childAt)}/${device.consent.childAt.slice(0, 4)}.`
            : 'Bạn chưa đồng ý. App chưa hoạt động trên máy này.'}
        </p>
      </div>

      <Dialog
        open={confirm === 'revoke'}
        onClose={() => setConfirm(null)}
        title="Gửi yêu cầu thu hồi đồng thuận?"
        footer={
          <>
            <Button onClick={() => setConfirm(null)}>Hủy</Button>
            <Button
              variant="primary"
              onClick={() => {
                dispatch({ type: 'sendRevokeRequest', deviceId: device.id, ...(note.trim() ? { note: note.trim() } : {}) })
                setConfirm(null)
                setNote('')
              }}
            >
              Gửi yêu cầu
            </Button>
          </>
        }
      >
        <p>Bố mẹ sẽ nhận được yêu cầu. Khi bố mẹ xác nhận, app ngừng ghi dữ liệu trên máy này ngay. Bố mẹ chỉ xác nhận, không từ chối được.</p>
        <label className="mt-3 flex flex-col gap-1.5 text-ink">
          <span className="text-[13px] font-semibold">Lời nhắn cho bố mẹ (không bắt buộc)</span>
          <textarea
            value={note}
            onChange={(e) => setNote(e.target.value)}
            maxLength={200}
            className="h-20 resize-none rounded-control border border-axis bg-surface px-3 py-2.5 text-sm focus:border-primary"
          />
        </label>
      </Dialog>

      <Dialog
        open={confirm === 'uninstall'}
        onClose={() => setConfirm(null)}
        title="Gỡ app khỏi máy này?"
        footer={
          <>
            <Button onClick={() => setConfirm(null)}>Hủy</Button>
            <Button
              variant="danger"
              onClick={() => {
                dispatch({ type: 'uninstallApp', deviceId: device.id })
                setConfirm(null)
                onClose()
              }}
            >
              Gỡ app
            </Button>
          </>
        }
      >
        App sẽ ngừng ghi dữ liệu ngay và biến khỏi máy này. Bố mẹ sẽ được báo là máy đã gỡ app. Dữ liệu cũ tự xóa sau tối đa 90 ngày.
      </Dialog>

      <Dialog open={confirm === 'parent'} onClose={() => setConfirm(null)} title="Bố mẹ gỡ app khỏi máy này">
        <ParentUninstallForm device={device} onCancel={() => setConfirm(null)} onDone={onClose} />
      </Dialog>
    </ChildWindow>
  )
}

function Panel({ title, children }: { title: string; children: ReactNode }) {
  return (
    <section className="rounded-card border border-line bg-surface p-5">
      <h2 className="mb-2 text-base font-semibold">{title}</h2>
      {children}
    </section>
  )
}

function Row({ ok, children }: { ok?: boolean; children: ReactNode }) {
  return (
    <div className="flex items-center gap-2.5 py-1.5 text-sm">
      {ok ? (
        <span className="grid size-6 shrink-0 place-items-center rounded-full bg-accent text-white">
          <Check className="size-3.5" strokeWidth={3} aria-hidden />
        </span>
      ) : (
        <span className="grid size-6 shrink-0 place-items-center rounded-full bg-danger-soft text-danger">
          <X className="size-3.5" strokeWidth={2.6} aria-hidden />
        </span>
      )}
      {children}
    </div>
  )
}
