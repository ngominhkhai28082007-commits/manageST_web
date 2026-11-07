import { useEffect, useRef, useState } from 'react'
import type { FormEvent } from 'react'
import { Link, useLocation, useNavigate } from 'react-router-dom'
import { Button } from '../../components/ui/Button.tsx'
import { PasswordField } from '../../components/ui/PasswordField.tsx'
import { TextField } from '../../components/ui/TextField.tsx'
import { useAuthApi } from '../authApi.ts'
import { AuthLayout, SkipIfLoggedIn } from '../AuthLayout.tsx'
import { GoogleFlow } from '../GoogleFlow.tsx'
import { GoogleButton, Notice, OrDivider } from '../parts.tsx'

type RouteState = { notice?: string; from?: string } | null

export default function Login() {
  const auth = useAuthApi()
  const navigate = useNavigate()
  const location = useLocation()
  const routeState = location.state as RouteState

  const [id, setId] = useState('')
  const [password, setPassword] = useState('')
  const [fieldErrors, setFieldErrors] = useState<{ id?: string; password?: string }>({})
  const [failure, setFailure] = useState<{ title?: string; message: string } | null>(null)
  const [loading, setLoading] = useState(false)
  const [googleOpen, setGoogleOpen] = useState(false)
  // Rời màn hình khi đang chờ máy chủ thì đừng cập nhật gì nữa.
  const mounted = useRef(true)
  useEffect(() => {
    mounted.current = true
    return () => {
      mounted.current = false
    }
  }, [])

  const submit = async (e: FormEvent) => {
    e.preventDefault()
    if (loading) return
    const errors = {
      ...(id.trim() ? {} : { id: 'Nhập số điện thoại hoặc tên đăng nhập.' }),
      ...(password ? {} : { password: 'Nhập mật khẩu.' }),
    }
    setFieldErrors(errors)
    setFailure(null)
    if (Object.keys(errors).length > 0) return

    setLoading(true)
    const result = await auth.login(id, password)
    if (!mounted.current) return
    if (result.ok) {
      navigate(routeState?.from ?? '/phu-huynh/tong-quan', { replace: true })
      return
    }
    setLoading(false)
    setFailure({ title: result.title, message: result.message })
  }

  return (
    <AuthLayout title="Chào mừng trở lại!" subtitle="Đăng nhập để quản lý thiết bị của con.">
      <SkipIfLoggedIn />
      {routeState?.notice && <Notice tone="ok" title={routeState.notice} />}
      {failure && (
        <Notice tone="error" title={failure.title ?? 'Thông tin đăng nhập không đúng.'}>
          {failure.message}
        </Notice>
      )}
      <form className="flex flex-col gap-4" onSubmit={submit} noValidate>
        <TextField
          label="Số điện thoại hoặc tên đăng nhập"
          autoComplete="username"
          autoFocus
          value={id}
          onChange={(e) => setId(e.target.value)}
          error={fieldErrors.id}
          placeholder="Nhập số điện thoại hoặc tên đăng nhập"
          disabled={loading}
        />
        <div>
          <PasswordField
            label="Mật khẩu"
            autoComplete="current-password"
            value={password}
            onChange={(e) => setPassword(e.target.value)}
            error={fieldErrors.password}
            placeholder="Nhập mật khẩu"
            disabled={loading}
          />
          <Link to="/quen-mat-khau" className="mt-1.5 inline-block rounded-md text-[13px] font-semibold text-primary underline underline-offset-4">
            Quên mật khẩu?
          </Link>
        </div>
        <Button type="submit" variant="primary" className="h-12 w-full" loading={loading}>
          {loading ? 'Đang đăng nhập…' : 'Đăng nhập'}
        </Button>
      </form>
      <OrDivider />
      <GoogleButton disabled={loading} onClick={() => setGoogleOpen(true)} />
      <p className="text-center text-sm text-muted">
        Chưa có tài khoản?{' '}
        <Link to="/dang-ky" className="rounded-md font-semibold text-primary underline underline-offset-4">
          Đăng ký ngay
        </Link>
      </p>
      {googleOpen && <GoogleFlow onClose={() => setGoogleOpen(false)} />}
    </AuthLayout>
  )
}
