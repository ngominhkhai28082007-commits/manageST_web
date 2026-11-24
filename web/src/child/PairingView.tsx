import { Check, X } from 'lucide-react'
import { useState } from 'react'
import type { ReactNode } from 'react'
import { Link } from 'react-router-dom'
import { Button } from '../components/ui/Button.tsx'
import { Card } from '../components/ui/Card.tsx'
import { LinkButton } from '../components/ui/LinkButton.tsx'
import { OtpInput } from '../components/ui/OtpInput.tsx'
import { PAIRING_LENGTH, normalizePairingCode, validatePairingCode } from '../data/validation.ts'
import { WindowTitleBar } from './ChildWindow.tsx'

/** none: chưa có mã nào để nhập. code: nhập mã. consent: đọc và quyết định. agreed / declined: đã xong. */
export type PairingPhase = 'none' | 'code' | 'consent' | 'agreed' | 'declined'

type Props = {
  phase: PairingPhase
  deviceName?: string
  /** Những gì bố mẹ sẽ thấy / sẽ KHÔNG thấy, viết cho trẻ đọc. */
  collected: readonly string[]
  notCollected: readonly string[]
  /** Lỗi khi nhập mã (sai mã, hết hạn). Chỉ hiện cho đúng mã vừa thử; sửa mã thì lỗi cũ biến mất. */
  codeError?: string
  busy?: boolean
  onSubmitCode: (code: string) => void
  onConsent: (agree: boolean) => void
  onReadPolicy: () => void
  /** Nơi đi tới sau khi đã kích hoạt ("Mở đồng hồ"). */
  openClockTo: string
}

/**
 * Màn ghép nối của máy mới: trẻ nhập mã do bố mẹ đọc, rồi đọc và đồng ý (hoặc không đồng ý).
 * App chỉ được kích hoạt khi cả hai bên cùng đồng ý (Quy định 4). Phần hiển thị dùng chung cho bản "máy chủ giả"
 * (đọc từ state.pairing) và bản máy chủ thật (gọi /enroll/claim và /enroll/consent).
 */
export function PairingView(props: Props) {
  const { phase, deviceName, collected, notCollected, codeError, busy, onSubmitCode, onConsent, onReadPolicy, openClockTo } = props
  const [code, setCode] = useState('')
  const [lastTried, setLastTried] = useState<string | null>(null)
  const [understood, setUnderstood] = useState(false)

  const formatError = validatePairingCode(code)
  const serverError = codeError && lastTried === code ? codeError : undefined

  let body: ReactNode
  if (phase === 'none') {
    body = (
      <Message title="Chưa có mã ghép nối nào" actions={<LinkButton to="/may-tre">Về màn hình máy</LinkButton>}>
        Nhờ bố mẹ mở mục “Trẻ em và thiết bị”, chọn “Thêm thiết bị” để lấy mã gồm 8 ký tự. Sau đó bạn quay lại đây để nhập.
      </Message>
    )
  } else if (phase === 'code') {
    body = (
      <form
        className="mx-auto flex max-w-[480px] flex-col items-center gap-5 py-8 text-center"
        onSubmit={(e) => {
          e.preventDefault()
          if (formatError || busy) return
          setLastTried(code)
          onSubmitCode(code)
        }}
      >
        <div>
          <h1 className="text-[28px] font-bold tracking-tight">Nhập mã ghép nối</h1>
          <p className="mt-1.5 text-sm text-muted">
            Mã gồm 8 ký tự (chữ và số), bố mẹ đọc trên màn hình của bố mẹ.
            {deviceName ? ` Máy này sẽ được ghép là “${deviceName}”.` : ''}
          </p>
        </div>
        <OtpInput
          value={code}
          onChange={(next) => setCode(normalizePairingCode(next))}
          length={PAIRING_LENGTH}
          charset="code"
          label="Mã ghép nối 8 ký tự"
          invalid={Boolean(serverError)}
          autoFocus
        />
        <p role="alert" className="min-h-5 text-sm font-semibold text-danger">
          {serverError}
        </p>
        <Button type="submit" variant="primary" className="min-w-[200px]" disabled={formatError !== null} loading={busy}>
          Tiếp tục
        </Button>
        <p className="text-xs text-faint">Mã chỉ dùng một lần và hết hạn sau 10 phút. Hết hạn thì nhờ bố mẹ tạo mã mới.</p>
      </form>
    )
  } else if (phase === 'consent') {
    body = (
      <div className="flex flex-col gap-4 p-8">
        <div>
          <h1 className="text-[28px] font-bold tracking-tight">Bố mẹ muốn quản lý thời gian dùng máy cùng bạn</h1>
          <p className="mt-1.5 text-sm text-muted">Hãy đọc kỹ. App chỉ hoạt động khi bạn cũng đồng ý.</p>
        </div>
        <div className="grid grid-cols-2 gap-4">
          <Card title="Bố mẹ sẽ thấy">
            <ul>
              {collected.map((text) => (
                <li key={text} className="flex items-center gap-2.5 py-1.5 text-sm">
                  <span className="grid size-6 shrink-0 place-items-center rounded-full bg-accent text-white">
                    <Check className="size-3.5" strokeWidth={3} aria-hidden />
                  </span>
                  {text}
                </li>
              ))}
            </ul>
          </Card>
          <Card title="Bố mẹ sẽ KHÔNG thấy">
            <ul>
              {notCollected.map((text) => (
                <li key={text} className="flex items-center gap-2.5 py-1.5 text-sm">
                  <span className="grid size-6 shrink-0 place-items-center rounded-full bg-danger-soft text-danger">
                    <X className="size-3.5" strokeWidth={2.6} aria-hidden />
                  </span>
                  {text}
                </li>
              ))}
            </ul>
          </Card>
        </div>
        <button type="button" onClick={onReadPolicy} className="self-start rounded-md text-[13px] font-semibold text-primary underline underline-offset-4">
          Đọc toàn bộ quy tắc (Chính sách)
        </button>
        <label className="flex items-center gap-2.5 text-sm">
          <input type="checkbox" checked={understood} onChange={(e) => setUnderstood(e.target.checked)} className="size-5 accent-primary" />
          Mình đã đọc và hiểu.
        </label>
        <p role="alert" className="min-h-5 text-sm font-semibold text-danger">
          {codeError}
        </p>
        <div className="flex justify-between gap-3">
          <Button className="min-w-[200px]" disabled={busy} onClick={() => onConsent(false)}>
            Không đồng ý
          </Button>
          <Button variant="primary" className="min-w-[200px]" disabled={!understood} loading={busy} onClick={() => onConsent(true)}>
            Mình đồng ý
          </Button>
        </div>
        <p className="text-xs text-faint">Nếu bạn không đồng ý, app sẽ không được kích hoạt.</p>
      </div>
    )
  } else if (phase === 'agreed') {
    body = (
      <Message tone="ok" title="Giờ Xanh đã được kích hoạt trên máy này" actions={<LinkButton variant="primary" to={openClockTo}>Mở đồng hồ</LinkButton>}>
        Biểu tượng đồng hồ luôn hiện ở khay hệ thống để bạn biết app đang chạy. Bạn xem lại đúng những gì bố mẹ thấy ở “Màn hình minh bạch”.
      </Message>
    )
  } else {
    body = (
      <Message tone="no" title="Bạn đã không đồng ý" actions={<LinkButton to="/">Về trang đầu</LinkButton>}>
        App chưa được kích hoạt và không thu thập gì trên máy này. Nếu bạn đổi ý, nhờ bố mẹ tạo mã mới.
      </Message>
    )
  }

  return (
    <div className="min-h-screen bg-desk px-6 py-10">
      <div className="mx-auto mb-4 flex w-[1000px] max-w-full justify-end text-[13px]">
        <Link to="/" className="rounded-md font-semibold text-primary underline underline-offset-4">
          Về trang đầu
        </Link>
      </div>
      <div className="mx-auto w-[1000px] max-w-full overflow-hidden rounded-2xl border border-axis bg-canvas shadow-float">
        <WindowTitleBar title="Cài đặt cho máy này" />
        {body}
      </div>
    </div>
  )
}

function Message({ title, tone, actions, children }: { title: string; tone?: 'ok' | 'no'; actions: ReactNode; children: ReactNode }) {
  return (
    <div className="mx-auto flex max-w-[480px] flex-col items-center gap-3 px-6 py-14 text-center">
      {tone && (
        <span className={`grid size-[76px] place-items-center rounded-full ${tone === 'ok' ? 'bg-accent text-white' : 'bg-danger-soft text-danger'}`}>
          {tone === 'ok' ? <Check className="size-[38px]" strokeWidth={2.6} aria-hidden /> : <X className="size-[38px]" strokeWidth={2.6} aria-hidden />}
        </span>
      )}
      <h1 className="text-2xl font-bold">{title}</h1>
      <p className="text-sm leading-relaxed text-muted">{children}</p>
      <div className="mt-2">{actions}</div>
    </div>
  )
}
