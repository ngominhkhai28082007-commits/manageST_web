import { useEffect, useRef, useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { Avatar } from '../components/ui/Avatar.tsx'
import { Button } from '../components/ui/Button.tsx'
import { Dialog } from '../components/ui/Dialog.tsx'
import { SecondFactorInput } from './SecondFactorInput.tsx'
import { TextField } from '../components/ui/TextField.tsx'
import { validateEmail } from '../data/validation.ts'
import { useAuthApi } from './authApi.ts'

/** Email Google mẫu theo thiết kế (chưa có tài khoản, nên đi qua bước "Tạo tài khoản bằng Google này?"). */
const SAMPLE_GOOGLE = 'tenminhhoa@gmail.com'

/**
 * "Tiếp tục với Google" giả lập, gồm hai hộp thoại nối nhau: chọn tài khoản, rồi (nếu là email mới) xác nhận tạo tài khoản.
 * Ứng dụng không bao giờ nhận mật khẩu Gmail: thật ra cửa sổ chọn tài khoản là của Google, ở đây chỉ vẽ lại để trình bày.
 */
export function GoogleFlow({ onClose }: { onClose: () => void }) {
  const auth = useAuthApi()
  const navigate = useNavigate()
  const [step, setStep] = useState<'choose' | 'create' | 'totp'>('choose')
  const [code, setCode] = useState('')
  const [email, setEmail] = useState(SAMPLE_GOOGLE)
  const [other, setOther] = useState(false)
  const [otherEmail, setOtherEmail] = useState('')
  const [error, setError] = useState<string | undefined>()
  const [loading, setLoading] = useState(false)
  // Rời màn hình khi đang chờ máy chủ thì đừng cập nhật gì nữa.
  const mounted = useRef(true)
  useEffect(() => {
    mounted.current = true
    return () => {
      mounted.current = false
    }
  }, [])

  const choose = async () => {
    const chosen = (other ? otherEmail : email).trim()
    const problem = validateEmail(chosen)
    if (problem) {
      setError(problem)
      return
    }
    setEmail(chosen)
    setError(undefined)
    setLoading(true)
    // Chưa có tài khoản dùng email này thì hỏi có muốn tạo không (create=false chỉ đăng nhập, không tự tạo).
    const result = await auth.google(chosen, false)
    if (!mounted.current) return
    setLoading(false)
    if (result === 'ok') navigate('/phu-huynh/tong-quan')
    else if (result === 'not-found') setStep('create')
    else if (result.totp) setStep('totp')
    else setError(result.error)
  }

  /** Tài khoản Google bật xác thực hai bước: không có mật khẩu riêng, nhưng vẫn cần mã của ứng dụng xác thực. */
  const confirmCode = async () => {
    if (code.length < 6) {
      setError('Nhập đủ 6 số đang hiện trong ứng dụng xác thực.')
      return
    }
    setLoading(true)
    setError(undefined)
    const result = await auth.google(email, false, code)
    if (!mounted.current) return
    setLoading(false)
    if (result === 'ok') {
      navigate('/phu-huynh/tong-quan')
      return
    }
    setCode('')
    setError(typeof result === 'object' ? result.error : 'Chưa đăng nhập được.')
  }

  if (step === 'totp') {
    return (
      <Dialog
        open
        onClose={onClose}
        title="Xác thực hai bước"
        footer={
          <>
            <Button onClick={onClose} disabled={loading}>
              Hủy
            </Button>
            <Button variant="primary" loading={loading} onClick={() => void confirmCode()}>
              {loading ? 'Đang kiểm tra…' : 'Đăng nhập'}
            </Button>
          </>
        }
      >
        <p>Tài khoản {email} đã bật xác thực hai bước. Nhập mã 6 số đang hiện trong ứng dụng xác thực trên điện thoại.</p>
        <div className="mt-4">
          <SecondFactorInput value={code} onChange={setCode} invalid={error !== undefined} autoFocus />
        </div>
        {error && (
          <p role="alert" className="mt-2 text-[13px] text-danger">
            {error}
          </p>
        )}
      </Dialog>
    )
  }

  const create = async () => {
    setLoading(true)
    const result = await auth.google(email, true)
    if (!mounted.current) return
    if (result === 'ok') {
      navigate('/phu-huynh/them-thiet-bi?tre=moi')
      return
    }
    setLoading(false)
    setError(typeof result === 'object' ? result.error : 'Chưa tạo được tài khoản.')
    setStep('choose')
  }

  if (step === 'create') {
    return (
      <Dialog
        open
        onClose={onClose}
        title="Tạo tài khoản bằng Google này?"
        footer={
          <>
            <Button onClick={onClose} disabled={loading}>
              Hủy
            </Button>
            <Button variant="primary" loading={loading} onClick={() => void create()}>
              {loading ? 'Đang tạo tài khoản…' : 'Tạo tài khoản'}
            </Button>
          </>
        }
      >
        <p>Chưa có tài khoản nào dùng email này.</p>
        <div className="mt-3 flex items-center gap-3 rounded-xl bg-gray-soft px-3.5 py-3 text-ink">
          <Avatar name={email.split('@')[0] ?? 'G'} tone="blue" />
          <span className="text-sm font-semibold">{email}</span>
        </div>
        <p className="mt-3">Tạo xong, bạn sẽ chuyển sang bước thêm thiết bị cho trẻ.</p>
      </Dialog>
    )
  }

  const pick = (useOther: boolean) => {
    setOther(useOther)
    setError(undefined)
  }

  return (
    <Dialog
      open
      onClose={onClose}
      title="Tiếp tục với Google"
      footer={
        <>
          <Button onClick={onClose} disabled={loading}>
            Hủy
          </Button>
          <Button variant="primary" loading={loading} onClick={() => void choose()}>
            {loading ? 'Đang đăng nhập…' : 'Tiếp tục'}
          </Button>
        </>
      }
    >
      <p className="rounded-control bg-primary-soft px-3.5 py-2.5 text-[13px] text-blue-ink">
        Chọn tài khoản trên cửa sổ của Google. Không nhập mật khẩu Gmail vào ứng dụng này.
      </p>
      <p className="mt-3 text-xs">Chọn tài khoản để tiếp tục với Giờ Xanh</p>
      <div role="radiogroup" aria-label="Tài khoản Google" className="mt-2 flex flex-col gap-2 text-ink">
        <label className="flex cursor-pointer items-center gap-3 rounded-xl border border-line px-3.5 py-3 has-[:checked]:border-primary has-[:checked]:bg-primary-soft">
          <input type="radio" name="g" checked={!other} onChange={() => pick(false)} className="size-4 accent-primary" />
          <Avatar name="Tên phụ huynh" tone="blue" size="sm" />
          <span className="text-sm">
            <b className="block">Tên phụ huynh</b>
            {SAMPLE_GOOGLE}
          </span>
        </label>
        <label className="flex cursor-pointer items-center gap-3 rounded-xl border border-line px-3.5 py-3 has-[:checked]:border-primary has-[:checked]:bg-primary-soft">
          <input type="radio" name="g" checked={other} onChange={() => pick(true)} className="size-4 accent-primary" />
          <span className="text-sm font-semibold">Sử dụng tài khoản khác</span>
        </label>
        {other && (
          <TextField
            label="Email Google"
            type="email"
            autoFocus
            value={otherEmail}
            onChange={(e) => {
              setOtherEmail(e.target.value)
              setError(undefined)
            }}
            error={error}
            placeholder="ten@gmail.com"
          />
        )}
      </div>
      {!other && error && (
        <p role="alert" className="mt-2 text-[13px] text-danger">
          {error}
        </p>
      )}
    </Dialog>
  )
}
