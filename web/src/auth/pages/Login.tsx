import { useEffect, useRef, useState } from 'react'
import type { FormEvent } from 'react'
import { Link, useLocation, useNavigate } from 'react-router-dom'
import { Button } from '../../components/ui/Button.tsx'
import { SecondFactorInput } from '../SecondFactorInput.tsx'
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
  // Mật khẩu đúng và tài khoản bật xác thực hai bước: bước thứ hai là nhập mã 6 số.
  const [totpStep, setTotpStep] = useState(false)
  const [code, setCode] = useState('')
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
    if (result.totp) {
      setTotpStep(true)
      return
    }
    setFailure({ title: result.title, message: result.message })
  }

  const submitCode = async (e: FormEvent) => {
    e.preventDefault()
    if (loading) return
    if (code.length < 6) {
      setFailure({ title: 'Mã chưa đủ.', message: 'Nhập đủ 6 số đang hiện trong ứng dụng xác thực, hoặc đủ 10 ký tự của mã dự phòng.' })
      return
    }
    setLoading(true)
    setFailure(null)
    const result = await auth.login(id, password, code)
    if (!mounted.current) return
    if (result.ok) {
      navigate(routeState?.from ?? '/phu-huynh/tong-quan', { replace: true })
      return
    }
    setLoading(false)
    setCode('')
    setFailure({ title: result.totp ? 'Mã chưa đúng.' : result.title, message: result.message })
  }

  if (totpStep) {
    return (
      <AuthLayout title="Xác thực hai bước" subtitle="Mở ứng dụng xác thực trên điện thoại và nhập mã 6 số của Giờ Xanh, hoặc dùng một mã dự phòng.">
        {failure && (
          <Notice tone="error" title={failure.title ?? 'Chưa đăng nhập được.'}>
            {failure.message}
          </Notice>
        )}
        <form className="flex flex-col gap-4" onSubmit={submitCode} noValidate>
          <SecondFactorInput value={code} onChange={setCode} invalid={failure !== null} autoFocus />
          <p className="text-[13px] text-muted">Mã 6 số đổi mỗi 30 giây. Nếu vừa đổi, nhập mã mới đang hiện. Mỗi mã dự phòng chỉ dùng được một lần.</p>
          <Button type="submit" variant="primary" className="h-12 w-full" loading={loading}>
            {loading ? 'Đang kiểm tra…' : 'Đăng nhập'}
          </Button>
        </form>
        <button
          type="button"
          onClick={() => {
            setTotpStep(false)
            setCode('')
            setFailure(null)
          }}
          className="self-center rounded-md text-sm font-semibold text-primary underline underline-offset-4"
        >
          Quay lại
        </button>
      </AuthLayout>
    )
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
