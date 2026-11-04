import { useState } from 'react'
import type { FormEvent } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import { Button } from '../../components/ui/Button.tsx'
import { TextField } from '../../components/ui/TextField.tsx'
import { useAuthApi } from '../authApi.ts'
import { AuthLayout } from '../AuthLayout.tsx'

/**
 * Bước 1 quên mật khẩu. Luôn đi tiếp dù tên nhập có tồn tại hay không: màn hình không tiết lộ ai có tài khoản
 * (đúng như câu "Nếu thông tin khớp một tài khoản...").
 */
export default function ForgotPassword() {
  const navigate = useNavigate()
  const auth = useAuthApi()
  const [id, setId] = useState('')
  const [error, setError] = useState<string | undefined>()
  const [loading, setLoading] = useState(false)

  const submit = async (e: FormEvent) => {
    e.preventDefault()
    if (loading) return
    if (!id.trim()) {
      setError('Nhập số điện thoại hoặc tên đăng nhập.')
      return
    }
    setLoading(true)
    const result = await auth.forgot(id.trim())
    if (!result.ok) {
      setLoading(false)
      setError(result.message)
      return
    }
    // Chế độ phát triển: máy chủ chưa nối cổng SMS nên gửi kèm mã để thử được; bản thật không có devCode.
    navigate('/quen-mat-khau/ma', { state: { id: id.trim(), devCode: result.devCode } })
  }

  return (
    <AuthLayout title="Quên mật khẩu" subtitle="Nếu thông tin khớp một tài khoản, chúng tôi sẽ gửi mã xác minh tới số điện thoại đã đăng ký.">
      <form className="flex flex-col gap-4" onSubmit={submit} noValidate>
        <TextField
          label="Số điện thoại hoặc tên đăng nhập"
          autoComplete="username"
          autoFocus
          value={id}
          onChange={(e) => {
            setId(e.target.value)
            setError(undefined)
          }}
          error={error}
          placeholder="Nhập số điện thoại hoặc tên đăng nhập"
          disabled={loading}
        />
        <Button type="submit" variant="primary" className="h-12 w-full" loading={loading}>
          {loading ? 'Đang gửi…' : 'Gửi mã xác minh'}
        </Button>
      </form>
      <p className="rounded-control bg-gray-soft px-3.5 py-3 text-[13px] text-muted">
        Tài khoản tạo bằng Google không có mật khẩu riêng, hãy dùng nút “Tiếp tục với Google” ở màn Đăng nhập.
      </p>
      <p className="text-center text-sm text-muted">
        Nhớ mật khẩu rồi?{' '}
        <Link to="/dang-nhap" className="rounded-md font-semibold text-primary underline underline-offset-4">
          Đăng nhập
        </Link>
      </p>
    </AuthLayout>
  )
}
