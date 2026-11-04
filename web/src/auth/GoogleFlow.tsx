import { useEffect, useRef, useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { Avatar } from '../components/ui/Avatar.tsx'
import { Button } from '../components/ui/Button.tsx'
import { Dialog } from '../components/ui/Dialog.tsx'
import { TextField } from '../components/ui/TextField.tsx'
import { useStore } from '../data/useStore.ts'
import { validateEmail } from '../data/validation.ts'

/** Email Google mẫu theo thiết kế (chưa có tài khoản, nên đi qua bước "Tạo tài khoản bằng Google này?"). */
const SAMPLE_GOOGLE = 'tenminhhoa@gmail.com'
const FAKE_DELAY_MS = 700

/**
 * "Tiếp tục với Google" giả lập, gồm hai hộp thoại nối nhau: chọn tài khoản, rồi (nếu là email mới) xác nhận tạo tài khoản.
 * Ứng dụng không bao giờ nhận mật khẩu Gmail: thật ra cửa sổ chọn tài khoản là của Google, ở đây chỉ vẽ lại để trình bày.
 */
export function GoogleFlow({ onClose }: { onClose: () => void }) {
  const { state, dispatch } = useStore()
  const navigate = useNavigate()
  const [step, setStep] = useState<'choose' | 'create'>('choose')
  const [email, setEmail] = useState(SAMPLE_GOOGLE)
  const [other, setOther] = useState(false)
  const [otherEmail, setOtherEmail] = useState('')
  const [error, setError] = useState<string | undefined>()
  const [loading, setLoading] = useState(false)
  const timer = useRef<number | undefined>(undefined)
  useEffect(() => () => window.clearTimeout(timer.current), [])

  const exists = (e: string) => state.accounts.some((a) => a.googleEmail?.toLowerCase() === e.trim().toLowerCase())

  const choose = () => {
    const chosen = (other ? otherEmail : email).trim()
    const problem = validateEmail(chosen)
    if (problem) {
      setError(problem)
      return
    }
    setEmail(chosen)
    if (!exists(chosen)) {
      setStep('create')
      return
    }
    setLoading(true)
    timer.current = window.setTimeout(() => {
      dispatch({ type: 'googleSignIn', email: chosen, create: false })
      navigate('/phu-huynh/tong-quan')
    }, FAKE_DELAY_MS)
  }

  const create = () => {
    setLoading(true)
    timer.current = window.setTimeout(() => {
      dispatch({ type: 'googleSignIn', email, create: true })
      navigate('/phu-huynh/them-thiet-bi?tre=moi')
    }, FAKE_DELAY_MS)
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
            <Button variant="primary" loading={loading} onClick={create}>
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
          <Button variant="primary" loading={loading} onClick={choose}>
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
          <input type="radio" name="g" checked={!other} onChange={() => setOther(false)} className="size-4 accent-primary" />
          <Avatar name="Tên phụ huynh" tone="blue" size="sm" />
          <span className="text-sm">
            <b className="block">Tên phụ huynh</b>
            {SAMPLE_GOOGLE}
          </span>
        </label>
        <label className="flex cursor-pointer items-center gap-3 rounded-xl border border-line px-3.5 py-3 has-[:checked]:border-primary has-[:checked]:bg-primary-soft">
          <input type="radio" name="g" checked={other} onChange={() => setOther(true)} className="size-4 accent-primary" />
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
    </Dialog>
  )
}
