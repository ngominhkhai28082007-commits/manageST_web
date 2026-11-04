import { useEffect, useState } from 'react'
import type { FormEvent } from 'react'
import { Link, Navigate, useLocation, useNavigate } from 'react-router-dom'
import { Button } from '../../components/ui/Button.tsx'
import { OtpInput } from '../../components/ui/OtpInput.tsx'
import { findAccount } from '../../data/validation.ts'
import { useStore } from '../../data/useStore.ts'
import { useAuthApi } from '../authApi.ts'
import { AuthLayout } from '../AuthLayout.tsx'
import { Notice } from '../parts.tsx'

const RESEND_SECONDS = 45

const pad = (n: number) => String(n).padStart(2, '0')

/** "0912345678" -> "0912 *** 678". */
function maskPhone(phone: string): string {
  return phone.length === 10 ? `${phone.slice(0, 4)} *** ${phone.slice(7)}` : 'số điện thoại đã đăng ký'
}

/**
 * Nhập mã xác minh 6 số. Bản bấm thử không gửi tin nhắn thật nên mã nào đủ 6 số cũng được.
 * Với máy chủ thật, mã được kiểm tra ở máy chủ (hết hạn 5 phút, sai 5 lần thì khóa). Chế độ phát triển của máy chủ
 * trả mã về để hiện ở đây, vì chưa nối cổng SMS.
 * Đếm ngược "Gửi lại mã sau 00:45" là đồng hồ thật của trình duyệt (khác đồng hồ giả lập của app).
 */
export default function VerifyCode() {
  const { state } = useStore()
  const auth = useAuthApi()
  const navigate = useNavigate()
  const routeState = useLocation().state as { id?: string; devCode?: string } | null
  const id = routeState?.id
  const [code, setCode] = useState('')
  const [devCode, setDevCode] = useState(routeState?.devCode)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState<string | undefined>()
  const [left, setLeft] = useState(RESEND_SECONDS)
  const [resent, setResent] = useState(false)

  useEffect(() => {
    if (left <= 0) return
    const t = window.setTimeout(() => setLeft((s) => s - 1), 1000)
    return () => window.clearTimeout(t)
  }, [left])

  // Vào thẳng địa chỉ này mà chưa qua bước nhập tên đăng nhập thì quay lại bước đầu.
  if (!id) return <Navigate to="/quen-mat-khau" replace />

  const account = findAccount(state.accounts, id)

  const submit = async (e: FormEvent) => {
    e.preventDefault()
    if (loading) return
    if (code.length < 6) {
      setError('Nhập đủ 6 số.')
      return
    }
    setLoading(true)
    const result = await auth.verifyCode(id, code)
    if (!result.ok) {
      setLoading(false)
      setError(result.message)
      return
    }
    navigate('/quen-mat-khau/dat-lai', { state: { id, resetToken: result.resetToken } })
  }

  const resend = async () => {
    const result = await auth.forgot(id)
    if (!result.ok) {
      setError(result.message)
      return
    }
    setDevCode(result.devCode)
    setLeft(RESEND_SECONDS)
    setResent(true)
  }

  return (
    <AuthLayout
      title="Nhập mã xác minh"
      subtitle={`Mã gồm 6 số vừa gửi tới ${account ? `số ${maskPhone(account.phone)}` : 'số điện thoại đã đăng ký'}. Mã có hiệu lực trong 5 phút.`}
    >
      {devCode && (
        <Notice tone="ok" title={`Chế độ phát triển: mã của bạn là ${devCode}`}>
          Máy chủ chưa nối cổng SMS nên hiện mã ở đây để thử. Bản chạy thật chỉ gửi mã qua tin nhắn.
        </Notice>
      )}
      <form className="flex flex-col gap-4" onSubmit={submit}>
        <OtpInput
          value={code}
          onChange={(v) => {
            setCode(v)
            setError(undefined)
          }}
          label="Mã xác minh 6 số"
          invalid={Boolean(error)}
          autoFocus
        />
        <p role="alert" className="min-h-5 text-center text-sm font-semibold text-danger">
          {error}
        </p>
        <Button type="submit" variant="primary" className="h-12 w-full" loading={loading}>
          {loading ? 'Đang kiểm tra…' : 'Xác minh'}
        </Button>
      </form>
      <p className="text-center text-sm text-muted" aria-live="polite">
        {left > 0 ? (
          <>Gửi lại mã sau 00:{pad(left)}</>
        ) : (
          <button
            type="button"
            className="rounded-md font-semibold text-primary underline underline-offset-4"
            onClick={() => void resend()}
          >
            Gửi lại mã
          </button>
        )}
        {resent && left > 0 && <span className="block text-xs text-faint">Đã gửi lại mã mới.</span>}
      </p>
      <p className="text-center text-sm text-muted">
        Sai số điện thoại?{' '}
        <Link to="/quen-mat-khau" className="rounded-md font-semibold text-primary underline underline-offset-4">
          Quay lại
        </Link>
      </p>
    </AuthLayout>
  )
}
