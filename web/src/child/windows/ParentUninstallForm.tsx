import { useState } from 'react'
import type { FormEvent } from 'react'
import { ApiError } from '../../api/http.ts'
import { SecondFactorInput } from '../../auth/SecondFactorInput.tsx'
import { Button } from '../../components/ui/Button.tsx'
import { PasswordField } from '../../components/ui/PasswordField.tsx'
import { useRemote } from '../../data/remote/useRemote.ts'
import type { Device } from '../../data/types.ts'
import { useStore } from '../../data/useStore.ts'
import { parentPasswordError } from '../../data/validation.ts'

/**
 * Phụ huynh gỡ app ngay trên máy trẻ bằng mật khẩu của mình (đề F4.5), có ghi nhật ký.
 * Đường này thêm vào chứ không thay nút "Gỡ app": trẻ tự gỡ không cần mật khẩu nào (Quy định 4).
 */
export function ParentUninstallForm({ device, onCancel, onDone }: { device: Device; onCancel: () => void; onDone: () => void }) {
  const { state, dispatch } = useStore()
  const remote = useRemote()
  const [password, setPassword] = useState('')
  const [code, setCode] = useState('')
  const [needsCode, setNeedsCode] = useState(false)
  const [error, setError] = useState<{ at: 'password' | 'code'; text: string } | null>(null)
  const [busy, setBusy] = useState(false)

  const submit = async (e: FormEvent) => {
    e.preventDefault()
    if (busy) return
    const problem = password === '' ? 'Nhập mật khẩu của bố mẹ.' : remote ? null : parentPasswordError(state, password)
    if (problem) {
      setError({ at: 'password', text: problem })
      return
    }
    if (needsCode && code.length < 6) {
      setError({ at: 'code', text: 'Nhập đủ 6 số trong ứng dụng xác thực, hoặc đủ 10 ký tự của mã dự phòng.' })
      return
    }
    setError(null)
    if (!remote) {
      dispatch({ type: 'uninstallByParent', deviceId: device.id })
      onDone()
      return
    }
    setBusy(true)
    try {
      await remote.uninstallByParent(password, needsCode ? code : undefined)
      onDone()
    } catch (err) {
      setBusy(false)
      const reason = err instanceof ApiError ? err.code : undefined
      if (reason === 'totp_required' && !needsCode) {
        setNeedsCode(true)
        return
      }
      const wrongCode = reason === 'totp_wrong'
      if (wrongCode) setCode('')
      setError({ at: wrongCode ? 'code' : 'password', text: err instanceof ApiError ? err.message : 'Không gỡ được. Hãy thử lại.' })
    }
  }

  return (
    <form onSubmit={(e) => void submit(e)} noValidate className="flex flex-col gap-4">
      <p>
        App ngừng ghi dữ liệu ngay và biến khỏi máy này. Việc gỡ được ghi vào nhật ký mà cả bố mẹ và con đều xem được.
      </p>
      <div className="text-ink">
        <PasswordField
          label="Mật khẩu của bố mẹ"
          value={password}
          onChange={(e) => {
            setPassword(e.target.value)
            setError(null)
          }}
          error={error?.at === 'password' ? error.text : undefined}
          autoComplete="off"
          data-autofocus
        />
      </div>
      {needsCode && (
        <div className="flex flex-col gap-3 text-ink">
          <p className="text-center">Tài khoản này bật xác thực hai bước. Nhập mã trong ứng dụng xác thực trên điện thoại.</p>
          <SecondFactorInput
            value={code}
            onChange={(v) => {
              setCode(v)
              setError(null)
            }}
            invalid={error?.at === 'code'}
            autoFocus
          />
          {error?.at === 'code' && (
            <p role="alert" className="text-center text-xs font-semibold text-danger">
              {error.text}
            </p>
          )}
        </div>
      )}
      <div className="mt-2 flex flex-wrap justify-end gap-2">
        <Button onClick={onCancel}>Hủy</Button>
        <Button type="submit" variant="danger" loading={busy}>
          Gỡ app
        </Button>
      </div>
    </form>
  )
}
