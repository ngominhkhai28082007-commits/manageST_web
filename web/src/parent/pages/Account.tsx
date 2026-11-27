import { Check, Copy, Download, KeyRound, ShieldCheck, Trash2 } from 'lucide-react'
import { useEffect, useRef, useState } from 'react'
import type { FormEvent } from 'react'
import { useNavigate } from 'react-router-dom'
import { IS_REMOTE } from '../../api/config.ts'
import { ApiError, api } from '../../api/http.ts'
import { PARENT_SESSION } from '../../api/session.ts'
import { Badge } from '../../components/ui/Badge.tsx'
import { Button } from '../../components/ui/Button.tsx'
import { QrCode } from '../../components/QrCode.tsx'
import { Card } from '../../components/ui/Card.tsx'
import { Dialog } from '../../components/ui/Dialog.tsx'
import { PasswordField } from '../../components/ui/PasswordField.tsx'
import { TextField } from '../../components/ui/TextField.tsx'
import { OtpInput } from '../../components/ui/OtpInput.tsx'
import { SecondFactorInput } from '../../auth/SecondFactorInput.tsx'
import { useSelector, useStore } from '../../data/useStore.ts'
import { Topbar } from '../Topbar.tsx'

type Me = { username: string; displayName: string; phone: string | null; googleEmail: string | null; totpEnabled: boolean; backupCodesLeft: number; hasPassword: boolean }
/** Trả lời của lúc bật và của lúc tạo bộ mã dự phòng mới: mã gốc chỉ hiện đúng lần này. */
type MeWithCodes = Me & { backupCodes: string[] }
type Setup = { secret: string; uri: string }
/** off: đang tắt. setup: đã có khóa, chờ nhập mã để bật. on: đang bật. disabling: đang hỏi mã để tắt. renewing: đang hỏi mã để lấy bộ mã dự phòng mới. */
type Mode = 'off' | 'setup' | 'on' | 'disabling' | 'renewing'

const call = <T,>(method: string, path: string, body?: unknown) => api<T>(method, path, { token: PARENT_SESSION, body })
const messageOf = (error: unknown) => (error instanceof ApiError ? error.message : 'Không thực hiện được. Hãy thử lại.')

/** "JBSWY3DPEHPK3PXP..." thành nhóm 4 ký tự cho dễ gõ tay vào ứng dụng xác thực. */
function groupSecret(secret: string): string {
  return secret.match(/.{1,4}/g)?.join(' ') ?? secret
}

/** Tài khoản và bảo mật: thông tin đăng nhập, và xác thực hai bước bằng ứng dụng xác thực (TOTP, đề F5.1 điểm cộng). */
export default function Account() {
  const local = useSelector((s) => s.accounts.find((a) => a.username === s.sessionUser))
  const [me, setMe] = useState<Me | null>(null)
  const [loadError, setLoadError] = useState<string | null>(null)

  useEffect(() => {
    if (!IS_REMOTE) return
    let alive = true
    call<Me>('GET', '/auth/me')
      .then((m) => alive && setMe(m))
      .catch((e) => alive && setLoadError(messageOf(e)))
    return () => {
      alive = false
    }
  }, [])

  const info = IS_REMOTE ? me : local ? { ...local, phone: local.phone || null, googleEmail: local.googleEmail ?? null, totpEnabled: false, backupCodesLeft: 0, hasPassword: true } : null

  return (
    <>
      <Topbar title="Tài khoản và bảo mật" />
      <div className="grid max-w-[760px] gap-4">
        <Card title="Thông tin đăng nhập">
          {loadError && <p className="text-sm text-danger">{loadError}</p>}
          {info && (
            <dl className="grid grid-cols-[minmax(0,140px)_minmax(0,1fr)] gap-x-4 gap-y-2 text-sm">
              <dt className="text-muted">Tên đăng nhập</dt>
              <dd className="font-semibold break-all">{info.username}</dd>
              <dt className="text-muted">Số điện thoại</dt>
              <dd className="font-semibold">{info.phone ?? '—'}</dd>
              <dt className="text-muted">Google</dt>
              <dd className="font-semibold break-all">{info.googleEmail ?? 'Chưa liên kết'}</dd>
            </dl>
          )}
        </Card>
        {IS_REMOTE ? (
          me && (
            <>
              <TwoFactorCard enabled={me.totpEnabled} left={me.backupCodesLeft} account={me.username} onChange={(m) => setMe(m)} />
              <DeleteAccountCard me={me} />
            </>
          )
        ) : (
          <Card title="Xác thực hai bước">
            <p className="text-sm text-muted">
              Bản chạy thử trong trình duyệt không có máy chủ nên chưa bật được. Chạy cùng máy chủ thật (<code>npm run dev:api</code>) để dùng tính năng này.
            </p>
          </Card>
        )}
      </div>
    </>
  )
}

/** Xóa tài khoản: quyền xóa của chủ dữ liệu. Xác nhận lại bằng mật khẩu (Google: gõ lại tên đăng nhập) và mã hai bước nếu đang bật. */
function DeleteAccountCard({ me }: { me: Me }) {
  const { dispatch } = useStore()
  const navigate = useNavigate()
  const [open, setOpen] = useState(false)
  const [secret, setSecret] = useState('')
  const [code, setCode] = useState('')
  const [error, setError] = useState<string | null>(null)
  const [busy, setBusy] = useState(false)

  const close = () => {
    if (busy) return
    setOpen(false)
    setSecret('')
    setCode('')
    setError(null)
  }

  const submit = async (e?: FormEvent) => {
    e?.preventDefault()
    if (busy) return
    if (!secret.trim()) {
      setError(me.hasPassword ? 'Nhập mật khẩu để xác nhận.' : 'Gõ lại tên đăng nhập để xác nhận.')
      return
    }
    if (me.totpEnabled && code.length < 6) {
      setError('Nhập mã 6 số trong ứng dụng xác thực (hoặc một mã dự phòng).')
      return
    }
    setBusy(true)
    setError(null)
    try {
      await call('POST', '/auth/account/delete', {
        ...(me.hasPassword ? { password: secret } : { confirmName: secret }),
        ...(me.totpEnabled ? { totpCode: code } : {}),
      })
      dispatch({ type: 'logout' })
      navigate('/', { replace: true })
    } catch (err) {
      setError(messageOf(err))
      setCode('')
      setBusy(false)
    }
  }

  return (
    <Card title="Xóa tài khoản">
      <p className="text-sm text-muted">
        Xóa tài khoản và toàn bộ dữ liệu của các con trên máy chủ: thời gian dùng, yêu cầu, nhật ký truy cập, chính sách. Các máy của con được báo
        ngừng ghi ngay. Không hoàn tác được. Muốn giữ lại số liệu thì tải báo cáo (CSV) ở màn Báo cáo trước.
      </p>
      <Button variant="danger" icon={Trash2} className="mt-4" onClick={() => setOpen(true)}>
        Xóa tài khoản…
      </Button>
      <Dialog
        open={open}
        onClose={close}
        title="Xóa tài khoản vĩnh viễn?"
        footer={
          <>
            <Button onClick={close} disabled={busy}>
              Giữ tài khoản
            </Button>
            <Button variant="danger" loading={busy} onClick={() => void submit()}>
              {busy ? 'Đang xóa…' : 'Xóa vĩnh viễn'}
            </Button>
          </>
        }
      >
        <form className="flex flex-col gap-4" onSubmit={submit} noValidate>
          <p>
            Tài khoản <b>{me.username}</b> và dữ liệu của các con sẽ bị xóa ngay trên máy chủ. Máy của các con không còn được quản lý.
          </p>
          {me.hasPassword ? (
            <PasswordField label="Mật khẩu" autoComplete="current-password" value={secret} onChange={(e) => setSecret(e.target.value)} data-autofocus />
          ) : (
            <TextField label="Gõ lại tên đăng nhập để xác nhận" value={secret} onChange={(e) => setSecret(e.target.value)} placeholder={me.username} data-autofocus />
          )}
          {me.totpEnabled && <SecondFactorInput value={code} onChange={setCode} invalid={error !== null} />}
          {error && (
            <p role="alert" className="text-[13px] text-danger">
              {error}
            </p>
          )}
          <button type="submit" hidden />
        </form>
      </Dialog>
    </Card>
  )
}

function TwoFactorCard({ enabled, left, account, onChange }: { enabled: boolean; left: number; account: string; onChange: (me: Me) => void }) {
  const [mode, setMode] = useState<Mode>(enabled ? 'on' : 'off')
  const [setup, setSetup] = useState<Setup | null>(null)
  const [code, setCode] = useState('')
  const [error, setError] = useState<string | null>(null)
  const [busy, setBusy] = useState(false)
  const [copied, setCopied] = useState(false)
  /** Bộ mã dự phòng vừa tạo, giữ trên màn hình cho tới khi phụ huynh bấm "Tôi đã lưu". */
  const [codes, setCodes] = useState<string[] | null>(null)
  const mounted = useRef(true)
  useEffect(() => {
    mounted.current = true
    return () => {
      mounted.current = false
    }
  }, [])

  const run = async (work: () => Promise<void>) => {
    setBusy(true)
    setError(null)
    try {
      await work()
    } catch (e) {
      if (mounted.current) {
        setError(messageOf(e))
        setCode('')
      }
    } finally {
      if (mounted.current) setBusy(false)
    }
  }

  const start = () =>
    run(async () => {
      const s = await call<Setup>('POST', '/auth/totp/setup')
      setSetup(s)
      setCode('')
      setMode('setup')
    })

  const confirm = (path: '/auth/totp/enable' | '/auth/totp/disable' | '/auth/totp/backup-codes', next: Mode) => {
    if (code.length < 6) {
      setError('Nhập đủ 6 số đang hiện trong ứng dụng xác thực.')
      return
    }
    void run(async () => {
      const m = await call<Me | MeWithCodes>('POST', path, { code })
      onChange(m)
      setCodes('backupCodes' in m ? m.backupCodes : null)
      setSetup(null)
      setCode('')
      setMode(next)
    })
  }

  const cancel = () => {
    setMode(enabled ? 'on' : 'off')
    setSetup(null)
    setCode('')
    setError(null)
  }

  const copy = async (text: string) => {
    try {
      await navigator.clipboard.writeText(text)
      setCopied(true)
      window.setTimeout(() => mounted.current && setCopied(false), 1600)
    } catch {
      // trình duyệt chặn quyền chép: người dùng vẫn chọn và chép tay được
    }
  }

  const download = (list: string[]) => {
    const text = `Giờ Xanh: mã dự phòng của ${account}\nMỗi mã chỉ dùng được một lần.\n\n${list.join('\n')}\n`
    const url = URL.createObjectURL(new Blob([text], { type: 'text/plain;charset=utf-8' }))
    const a = document.createElement('a')
    a.href = url
    a.download = 'gio-xanh-ma-du-phong.txt'
    a.click()
    URL.revokeObjectURL(url)
  }

  const on = mode === 'on' || mode === 'disabling' || mode === 'renewing'

  return (
    <Card
      title="Xác thực hai bước"
      action={
        on ? (
          <Badge tone="accent" dot>
            Đang bật
          </Badge>
        ) : (
          <Badge tone="neutral">Đang tắt</Badge>
        )
      }
    >
      <p className="text-sm text-muted">
        Khi bật, đăng nhập cần cả mật khẩu và mã 6 số từ ứng dụng xác thực trên điện thoại (Google Authenticator, Microsoft Authenticator…). Người biết
        mật khẩu của bạn cũng không vào được tài khoản, nơi có dữ liệu của con.
      </p>

      {mode === 'off' && (
        <Button variant="primary" icon={ShieldCheck} className="mt-4" loading={busy} onClick={() => void start()}>
          Bật xác thực hai bước
        </Button>
      )}

      {mode === 'setup' && setup && (
        <ol className="mt-4 flex flex-col gap-4 text-sm">
          <li className="flex flex-col gap-2">
            <b>1. Thêm Giờ Xanh vào ứng dụng xác thực</b>
            <span className="text-muted">Trong ứng dụng, chọn “Thêm tài khoản” rồi quét mã QR này bằng camera điện thoại:</span>
            <QrCode value={setup.uri} label="Mã QR để thêm Giờ Xanh vào ứng dụng xác thực" />
            <span className="text-muted">
              Không quét được? Chọn “Nhập khóa thiết lập”. Tên tài khoản: <b className="text-ink">{account}</b>. Khóa:
            </span>
            <div className="flex flex-wrap items-center gap-2">
              <code className="rounded-control bg-gray-soft px-3 py-2 font-mono text-[15px] tracking-wider break-all text-ink select-all">
                {groupSecret(setup.secret)}
              </code>
              <Button size="sm" icon={copied ? Check : Copy} onClick={() => void copy(setup.secret)}>
                {copied ? 'Đã chép' : 'Chép khóa'}
              </Button>
            </div>
            <a href={setup.uri} className="self-start rounded-md text-[13px] font-semibold text-primary underline underline-offset-4">
              Đang mở trang này trên điện thoại? Mở thẳng bằng ứng dụng xác thực
            </a>
          </li>
          <li className="flex flex-col gap-2">
            <b>2. Nhập mã 6 số ứng dụng đang hiện</b>
            <OtpInput label="Mã xác thực 6 số" align="start" value={code} onChange={setCode} invalid={error !== null} />
          </li>
        </ol>
      )}

      {mode === 'disabling' && (
        <div className="mt-4 flex flex-col gap-2 text-sm">
          <b>Nhập mã 6 số đang hiện để tắt</b>
          <SecondFactorInput value={code} onChange={setCode} invalid={error !== null} autoFocus />
        </div>
      )}

      {mode === 'renewing' && (
        <div className="mt-4 flex flex-col gap-2 text-sm">
          <b>Nhập mã 6 số đang hiện để tạo bộ mã dự phòng mới (bộ cũ sẽ hết hiệu lực)</b>
          <OtpInput label="Mã xác thực 6 số" align="start" value={code} onChange={setCode} invalid={error !== null} autoFocus />
        </div>
      )}

      {codes && (
        <div className="mt-4 flex flex-col gap-3 rounded-control bg-gray-soft p-4 text-sm">
          <b>Lưu các mã dự phòng này ngay</b>
          <p className="text-muted">
            Nếu mất điện thoại, mỗi mã dùng được một lần để đăng nhập thay mã 6 số. Giờ Xanh chỉ giữ bản băm nên <b className="text-ink">sẽ không hiện lại</b>.
          </p>
          <ul className="grid grid-cols-2 gap-x-6 gap-y-1 font-mono text-[15px] tracking-wider text-ink select-all">
            {codes.map((c) => (
              <li key={c}>{c}</li>
            ))}
          </ul>
          <div className="flex flex-wrap gap-2.5">
            <Button size="sm" icon={copied ? Check : Copy} onClick={() => void copy(codes.join('\n'))}>
              {copied ? 'Đã chép' : 'Chép tất cả'}
            </Button>
            <Button size="sm" icon={Download} onClick={() => download(codes)}>
              Tải về
            </Button>
            <Button size="sm" variant="primary" onClick={() => setCodes(null)}>
              Tôi đã lưu
            </Button>
          </div>
        </div>
      )}

      {error && (
        <p role="alert" className="mt-2 text-[13px] text-danger">
          {error}
        </p>
      )}

      {mode === 'setup' && (
        <div className="mt-4 flex flex-wrap gap-2.5">
          <Button variant="primary" icon={KeyRound} loading={busy} onClick={() => confirm('/auth/totp/enable', 'on')}>
            Bật
          </Button>
          <Button onClick={cancel} disabled={busy}>
            Hủy
          </Button>
        </div>
      )}
      {mode === 'on' && (
        <>
          <p className="mt-4 text-sm text-muted">
            Mã dự phòng còn dùng được: <b className="text-ink">{left}</b>
            {left <= 2 && ' (sắp hết, nên tạo bộ mới)'}.
          </p>
          <div className="mt-3 flex flex-wrap gap-2.5">
            <Button onClick={() => setMode('renewing')}>Tạo mã dự phòng mới</Button>
            <Button onClick={() => setMode('disabling')}>Tắt xác thực hai bước</Button>
          </div>
        </>
      )}
      {mode === 'renewing' && (
        <div className="mt-4 flex flex-wrap gap-2.5">
          <Button variant="primary" icon={KeyRound} loading={busy} onClick={() => confirm('/auth/totp/backup-codes', 'on')}>
            Tạo mã mới
          </Button>
          <Button onClick={cancel} disabled={busy}>
            Hủy
          </Button>
        </div>
      )}
      {mode === 'disabling' && (
        <div className="mt-4 flex flex-wrap gap-2.5">
          <Button variant="danger" loading={busy} onClick={() => confirm('/auth/totp/disable', 'off')}>
            Tắt
          </Button>
          <Button onClick={cancel} disabled={busy}>
            Giữ bật
          </Button>
        </div>
      )}
    </Card>
  )
}
