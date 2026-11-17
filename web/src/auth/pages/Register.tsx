import { useEffect, useRef, useState } from 'react'
import type { FormEvent } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import { Button } from '../../components/ui/Button.tsx'
import { PasswordField } from '../../components/ui/PasswordField.tsx'
import { TextField } from '../../components/ui/TextField.tsx'
import { digitsOnly, MIN_PASSWORD_LENGTH, validateRegister } from '../../data/validation.ts'
import type { RegisterErrors } from '../../data/validation.ts'
import { useAuthApi } from '../authApi.ts'
import { AuthLayout, SkipIfLoggedIn } from '../AuthLayout.tsx'
import { GoogleFlow } from '../GoogleFlow.tsx'
import { GoogleButton, Notice, OrDivider } from '../parts.tsx'

/** "0912345678" -> "0912 345 678" cho dễ đọc khi gõ. */
function groupPhone(value: string): string {
  const d = digitsOnly(value).slice(0, 10)
  return [d.slice(0, 4), d.slice(4, 7), d.slice(7)].filter(Boolean).join(' ')
}

export default function Register() {
  const auth = useAuthApi()
  const navigate = useNavigate()
  const [phone, setPhone] = useState('')
  const [username, setUsername] = useState('')
  const [password, setPassword] = useState('')
  const [confirm, setConfirm] = useState('')
  const [errors, setErrors] = useState<RegisterErrors>({})
  const [failure, setFailure] = useState<string | null>(null)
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
    const form = { phone, username, password, confirm }
    // Kiểm tra dạng dữ liệu ngay trên máy; chuyện "đã có người dùng" thì chỉ máy chủ biết.
    const found = validateRegister(form, [])
    setErrors(found)
    setFailure(null)
    if (Object.keys(found).length > 0) return
    setLoading(true)
    const result = await auth.register(form)
    if (!mounted.current) return
    if (result.ok) {
      navigate('/phu-huynh/them-thiet-bi?tre=moi')
      return
    }
    setLoading(false)
    if (result.errors) setErrors(result.errors)
    if (result.failure) setFailure(result.failure)
  }

  // Sửa ô nào thì lỗi của ô đó biến mất ngay, không đợi bấm lại.
  const clear = (key: keyof RegisterErrors) => setErrors((prev) => ({ ...prev, [key]: undefined }))

  return (
    <AuthLayout title="Tạo tài khoản phụ huynh" subtitle="Cùng con xây dựng thói quen sử dụng thiết bị.">
      <SkipIfLoggedIn />
      {failure && <Notice tone="error" title="Chưa tạo được tài khoản.">{failure}</Notice>}
      <form className="flex flex-col gap-4" onSubmit={submit} noValidate>
        <TextField
          label="Số điện thoại"
          type="tel"
          inputMode="numeric"
          autoComplete="tel"
          autoFocus
          value={phone}
          onChange={(e) => {
            setPhone(groupPhone(e.target.value))
            clear('phone')
          }}
          error={errors.phone}
          placeholder="0912 345 678"
          disabled={loading}
        />
        <TextField
          label="Tên đăng nhập"
          autoComplete="username"
          value={username}
          onChange={(e) => {
            setUsername(e.target.value)
            clear('username')
          }}
          error={errors.username}
          hint="Chữ không dấu, số, dấu chấm, gạch nối; có ít nhất một chữ cái."
          disabled={loading}
        />
        <PasswordField
          label="Mật khẩu"
          autoComplete="new-password"
          value={password}
          onChange={(e) => {
            setPassword(e.target.value)
            clear('password')
          }}
          error={errors.password}
          hint={`Ít nhất ${MIN_PASSWORD_LENGTH} ký tự.`}
          disabled={loading}
        />
        <PasswordField
          label="Xác nhận mật khẩu"
          autoComplete="new-password"
          value={confirm}
          onChange={(e) => {
            setConfirm(e.target.value)
            clear('confirm')
          }}
          error={errors.confirm}
          disabled={loading}
        />
        <Button type="submit" variant="primary" className="h-12 w-full" loading={loading}>
          {loading ? 'Đang tạo tài khoản…' : 'Tạo tài khoản'}
        </Button>
        <p className="text-center text-xs text-faint">
          Khi tạo tài khoản, bạn đồng ý với{' '}
          <Link to="/chinh-sach" className="rounded-md font-semibold text-primary underline underline-offset-4">
            Chính sách
          </Link>
          .
        </p>
      </form>
      <OrDivider />
      <GoogleButton disabled={loading} onClick={() => setGoogleOpen(true)} />
      <p className="text-center text-sm text-muted">
        Đã có tài khoản?{' '}
        <Link to="/dang-nhap" className="rounded-md font-semibold text-primary underline underline-offset-4">
          Đăng nhập
        </Link>
      </p>
      {googleOpen && <GoogleFlow onClose={() => setGoogleOpen(false)} />}
    </AuthLayout>
  )
}
