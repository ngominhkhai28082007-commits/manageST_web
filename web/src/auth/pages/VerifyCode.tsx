import { useEffect, useState } from 'react'
import type { FormEvent } from 'react'
import { Link, Navigate, useLocation, useNavigate } from 'react-router-dom'
import { Button } from '../../components/ui/Button.tsx'
import { OtpInput } from '../../components/ui/OtpInput.tsx'
import { findAccount } from '../../data/validation.ts'
import { useStore } from '../../data/useStore.ts'
import { AuthLayout } from '../AuthLayout.tsx'

const RESEND_SECONDS = 45

const pad = (n: number) => String(n).padStart(2, '0')

/** "0912345678" -> "0912 *** 678". */
function maskPhone(phone: string): string {
  return phone.length === 10 ? `${phone.slice(0, 4)} *** ${phone.slice(7)}` : 'số điện thoại đã đăng ký'
}

/**
 * Nhập mã xác minh 6 số. Bản bấm thử không gửi tin nhắn thật nên mã nào đủ 6 số cũng được.
 * Đếm ngược "Gửi lại mã sau 00:45" là đồng hồ thật của trình duyệt (khác đồng hồ giả lập của app).
 */
export default function VerifyCode() {
  const { state } = useStore()
  const navigate = useNavigate()
  const id = (useLocation().state as { id?: string } | null)?.id
  const [code, setCode] = useState('')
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

  const submit = (e: FormEvent) => {
    e.preventDefault()
    if (code.length < 6) {
      setError('Nhập đủ 6 số.')
      return
    }
    navigate('/quen-mat-khau/dat-lai', { state: { id } })
  }

  return (
    <AuthLayout
      title="Nhập mã xác minh"
      subtitle={`Mã gồm 6 số vừa gửi tới ${account ? `số ${maskPhone(account.phone)}` : 'số điện thoại đã đăng ký'}. Mã có hiệu lực trong 5 phút.`}
    >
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
        <Button type="submit" variant="primary" className="h-12 w-full">
          Xác minh
        </Button>
      </form>
      <p className="text-center text-sm text-muted" aria-live="polite">
        {left > 0 ? (
          <>Gửi lại mã sau 00:{pad(left)}</>
        ) : (
          <button
            type="button"
            className="rounded-md font-semibold text-primary underline underline-offset-4"
            onClick={() => {
              setLeft(RESEND_SECONDS)
              setResent(true)
            }}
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
