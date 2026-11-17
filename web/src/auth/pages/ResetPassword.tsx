import { useEffect, useRef, useState } from 'react'
import type { FormEvent } from 'react'
import { Link, Navigate, useLocation, useNavigate } from 'react-router-dom'
import { Button } from '../../components/ui/Button.tsx'
import { PasswordField } from '../../components/ui/PasswordField.tsx'
import { MIN_PASSWORD_LENGTH, validatePassword, validatePasswordConfirm } from '../../data/validation.ts'
import { useAuthApi } from '../authApi.ts'
import { AuthLayout } from '../AuthLayout.tsx'
import { Notice } from '../parts.tsx'

/**
 * Đặt mật khẩu mới sau khi xác minh. Đổi xong thì các phiên đăng nhập cũ bị đăng xuất (reducer lo) và quay về Đăng nhập.
 * Với tên không có tài khoản, màn này vẫn báo thành công để không lộ ai có tài khoản; chỉ là không có gì được đổi.
 */
export default function ResetPassword() {
  const auth = useAuthApi()
  const navigate = useNavigate()
  const routeState = useLocation().state as { id?: string; resetToken?: string } | null
  const id = routeState?.id
  const [password, setPassword] = useState('')
  const [confirm, setConfirm] = useState('')
  const [errors, setErrors] = useState<{ password?: string; confirm?: string }>({})
  const [failure, setFailure] = useState<string | null>(null)
  const [loading, setLoading] = useState(false)
  // Rời màn hình khi đang chờ máy chủ thì đừng cập nhật gì nữa.
  const mounted = useRef(true)
  useEffect(() => {
    mounted.current = true
    return () => {
      mounted.current = false
    }
  }, [])

  if (!id) return <Navigate to="/quen-mat-khau" replace />

  const submit = async (e: FormEvent) => {
    e.preventDefault()
    if (loading) return
    setFailure(null)
    const found = {
      ...(validatePassword(password) ? { password: validatePassword(password)! } : {}),
      ...(validatePasswordConfirm(password, confirm) ? { confirm: validatePasswordConfirm(password, confirm)! } : {}),
    }
    setErrors(found)
    if (Object.keys(found).length > 0) return
    setLoading(true)
    const result = await auth.resetPassword(id, routeState?.resetToken, password)
    if (!mounted.current) return
    if (!result.ok) {
      setLoading(false)
      setFailure(result.message)
      return
    }
    navigate('/dang-nhap', { replace: true, state: { notice: 'Đã đổi mật khẩu. Hãy đăng nhập bằng mật khẩu mới.' } })
  }

  return (
    <AuthLayout title="Đặt mật khẩu mới" subtitle="Lưu xong, bạn đăng nhập lại bằng mật khẩu mới. Các phiên đăng nhập cũ sẽ bị đăng xuất.">
      {failure && (
        <Notice tone="error" title="Chưa đổi được mật khẩu.">
          {failure}
        </Notice>
      )}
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
          hint={`Ít nhất ${MIN_PASSWORD_LENGTH} ký tự.`}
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
