import { useEffect, useRef, useState } from 'react'
import type { FormEvent } from 'react'
import { Link, useLocation, useNavigate } from 'react-router-dom'
import { Button } from '../../components/ui/Button.tsx'
import { PasswordField } from '../../components/ui/PasswordField.tsx'
import { TextField } from '../../components/ui/TextField.tsx'
import { findAccount, verifyLogin } from '../../data/validation.ts'
import { useStore } from '../../data/useStore.ts'
import { AuthLayout, SkipIfLoggedIn } from '../AuthLayout.tsx'
import { GoogleFlow } from '../GoogleFlow.tsx'
import { GoogleButton, Notice, OrDivider } from '../parts.tsx'

const FAKE_DELAY_MS = 700

type RouteState = { notice?: string; from?: string } | null

export default function Login() {
  const { state, dispatch } = useStore()
  const navigate = useNavigate()
  const location = useLocation()
  const routeState = location.state as RouteState

  const [id, setId] = useState('')
  const [password, setPassword] = useState('')
  const [fieldErrors, setFieldErrors] = useState<{ id?: string; password?: string }>({})
  const [failure, setFailure] = useState<string | null>(null)
  const [loading, setLoading] = useState(false)
  const [googleOpen, setGoogleOpen] = useState(false)
  const timer = useRef<number | undefined>(undefined)
  useEffect(() => () => window.clearTimeout(timer.current), [])

  const submit = (e: FormEvent) => {
    e.preventDefault()
    if (loading) return
    const errors = {
      ...(id.trim() ? {} : { id: 'Nhập số điện thoại hoặc tên đăng nhập.' }),
      ...(password ? {} : { password: 'Nhập mật khẩu.' }),
    }
    setFieldErrors(errors)
    setFailure(null)
    if (Object.keys(errors).length > 0) return

    const account = verifyLogin(state.accounts, id, password)
    setLoading(true)
    timer.current = window.setTimeout(() => {
      if (!account) {
        setLoading(false)
        // Tài khoản tạo bằng Google không có mật khẩu riêng: nói rõ để người dùng không loay hoay thử mật khẩu.
        const found = findAccount(state.accounts, id)
        setFailure(
          found && found.password === undefined
            ? 'Tài khoản này tạo bằng Google, không có mật khẩu riêng. Hãy dùng nút “Tiếp tục với Google”.'
            : 'Kiểm tra lại số điện thoại / tên đăng nhập và mật khẩu.',
        )
        return
      }
      dispatch({ type: 'login', username: account.username })
      navigate(routeState?.from ?? '/phu-huynh/tong-quan', { replace: true })
    }, FAKE_DELAY_MS)
  }

  return (
    <AuthLayout title="Chào mừng trở lại!" subtitle="Đăng nhập để quản lý thiết bị của con.">
      <SkipIfLoggedIn />
      {routeState?.notice && <Notice tone="ok" title={routeState.notice} />}
      {failure && (
        <Notice tone="error" title="Thông tin đăng nhập không đúng.">
          {failure}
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
