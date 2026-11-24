import { Check, Copy, KeyRound, ShieldCheck } from 'lucide-react'
import { useEffect, useRef, useState } from 'react'
import { IS_REMOTE } from '../../api/config.ts'
import { ApiError, api } from '../../api/http.ts'
import { PARENT_SESSION } from '../../api/session.ts'
import { Badge } from '../../components/ui/Badge.tsx'
import { Button } from '../../components/ui/Button.tsx'
import { Card } from '../../components/ui/Card.tsx'
import { OtpInput } from '../../components/ui/OtpInput.tsx'
import { useSelector } from '../../data/useStore.ts'
import { Topbar } from '../Topbar.tsx'

type Me = { username: string; displayName: string; phone: string | null; googleEmail: string | null; totpEnabled: boolean }
type Setup = { secret: string; uri: string }
/** off: đang tắt. setup: đã có khóa, chờ nhập mã để bật. on: đang bật. disabling: đang hỏi mã để tắt. */
type Mode = 'off' | 'setup' | 'on' | 'disabling'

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

  const info = IS_REMOTE ? me : local ? { ...local, phone: local.phone || null, googleEmail: local.googleEmail ?? null, totpEnabled: false } : null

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
          me && <TwoFactorCard enabled={me.totpEnabled} account={me.username} onChange={(m) => setMe(m)} />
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

function TwoFactorCard({ enabled, account, onChange }: { enabled: boolean; account: string; onChange: (me: Me) => void }) {
  const [mode, setMode] = useState<Mode>(enabled ? 'on' : 'off')
  const [setup, setSetup] = useState<Setup | null>(null)
  const [code, setCode] = useState('')
  const [error, setError] = useState<string | null>(null)
  const [busy, setBusy] = useState(false)
  const [copied, setCopied] = useState(false)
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

  const confirm = (path: '/auth/totp/enable' | '/auth/totp/disable', next: Mode) => {
    if (code.length < 6) {
      setError('Nhập đủ 6 số đang hiện trong ứng dụng xác thực.')
      return
    }
    void run(async () => {
      const m = await call<Me>('POST', path, { code })
      onChange(m)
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

  const copy = async () => {
    if (!setup) return
    try {
      await navigator.clipboard.writeText(setup.secret)
      setCopied(true)
      window.setTimeout(() => mounted.current && setCopied(false), 1600)
    } catch {
      // trình duyệt chặn quyền chép: người dùng vẫn chọn và chép tay được
    }
  }

  const on = mode === 'on' || mode === 'disabling'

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
            <span className="text-muted">
              Trong ứng dụng, chọn “Thêm tài khoản” rồi “Nhập khóa thiết lập”. Tên tài khoản: <b className="text-ink">{account}</b>. Khóa:
            </span>
            <div className="flex flex-wrap items-center gap-2">
              <code className="rounded-control bg-gray-soft px-3 py-2 font-mono text-[15px] tracking-wider break-all text-ink select-all">
                {groupSecret(setup.secret)}
              </code>
              <Button size="sm" icon={copied ? Check : Copy} onClick={() => void copy()}>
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
          <OtpInput label="Mã xác thực 6 số" align="start" value={code} onChange={setCode} invalid={error !== null} autoFocus />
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
        <Button className="mt-4" onClick={() => setMode('disabling')}>
          Tắt xác thực hai bước
        </Button>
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
