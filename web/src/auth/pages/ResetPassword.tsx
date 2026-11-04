import { useEffect, useRef, useState } from 'react'
import type { FormEvent } from 'react'
import { Link, Navigate, useLocation, useNavigate } from 'react-router-dom'
import { Button } from '../../components/ui/Button.tsx'
import { PasswordField } from '../../components/ui/PasswordField.tsx'
import { findAccount, validatePassword, validatePasswordConfirm } from '../../data/validation.ts'
import { useStore } from '../../data/useStore.ts'
import { AuthLayout } from '../AuthLayout.tsx'

const FAKE_DELAY_MS = 700

/**
 * Đặt mật khẩu mới sau khi xác minh. Đổi xong thì các phiên đăng nhập cũ bị đăng xuất (reducer lo) và quay về Đăng nhập.
 * Với tên không có tài khoản, màn này vẫn báo thành công để không lộ ai có tài khoản; chỉ là không có gì được đổi.
 */
export default function ResetPassword() {
  const { state, dispatch } = useStore()
  const navigate = useNavigate()
  const id = (useLocation().state as { id?: string } | null)?.id
  const [password, setPassword] = useState('')
  const [confirm, setConfirm] = useState('')
  const [errors, setErrors] = useState<{ password?: string; confirm?: string }>({})
  const [loading, setLoading] = useState(false)
  const timer = useRef<number | undefined>(undefined)
  useEffect(() => () => window.clearTimeout(timer.current), [])

  if (!id) return <Navigate to="/quen-mat-khau" replace />

  const submit = (e: FormEvent) => {
    e.preventDefault()
    if (loading) return
    const found = {
      ...(validatePassword(password) ? { password: validatePassword(password)! } : {}),
      ...(validatePasswordConfirm(password, confirm) ? { confirm: validatePasswordConfirm(password, confirm)! } : {}),
    }
    setErrors(found)
    if (Object.keys(found).length > 0) return
    const account = findAccount(state.accounts, id)
    setLoading(true)
    timer.current = window.setTimeout(() => {
      if (account) dispatch({ type: 'resetPassword', username: account.username, password })
      navigate('/dang-nhap', { replace: true, state: { notice: 'Đã đổi mật khẩu. Hãy đăng nhập bằng mật khẩu mới.' } })
    }, FAKE_DELAY_MS)
  }

  return (
    <AuthLayout title="Đặt mật khẩu mới" subtitle="Lưu xong, bạn đăng nhập lại bằng mật khẩu mới. Các phiên đăng nhập cũ sẽ bị đăng xuất.">
      <form className="flex flex-col gap-4" onSubmit={submit} noValidate>
        <PasswordField
          label="Mật khẩu mới"
          autoComplete="new-password"
          autoFocus
          value={password}
          onChange={(e) => {
            setPassword(e.target.value)
            setErrors((p) => ({ ...p, password: undefined }))
          }}
          error={errors.password}
          placeholder="Nhập mật khẩu mới"
          hint="Ít nhất 8 ký tự."
          disabled={loading}
        />
        <PasswordField
          label="Xác nhận mật khẩu mới"
          autoComplete="new-password"
          value={confirm}
          onChange={(e) => {
            setConfirm(e.target.value)
            setErrors((p) => ({ ...p, confirm: undefined }))
          }}
          error={errors.confirm}
          placeholder="Nhập lại mật khẩu mới"
          disabled={loading}
        />
        <Button type="submit" variant="primary" className="h-12 w-full" loading={loading}>
          {loading ? 'Đang lưu…' : 'Lưu mật khẩu mới'}
        </Button>
      </form>
      <p className="text-center text-sm">
        <Link to="/dang-nhap" className="rounded-md font-semibold text-primary underline underline-offset-4">
          Hủy và quay lại Đăng nhập
        </Link>
      </p>
    </AuthLayout>
  )
}
