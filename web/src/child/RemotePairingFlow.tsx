import { useState } from 'react'
import { ApiError, api } from '../api/http.ts'
import { deviceFingerprint } from '../api/session.ts'
import { useRemote } from '../data/remote/useRemote.ts'
import { PairingView } from './PairingView.tsx'
import type { PairingPhase } from './PairingView.tsx'

type Claim = {
  claimToken: string
  deviceName: string
  childName: string
  collected: string[]
  notCollected: string[]
}

type Consent = { agreed: boolean; refreshToken?: string; deviceId?: string }

/**
 * Bản máy chủ thật của màn ghép nối, theo đúng hai bước của /enroll:
 *   1. POST /enroll/claim: gửi mã 8 ký tự kèm dấu vân tay của máy. Đúng thì nhận về nội dung để đọc và một claimToken dùng một lần.
 *   2. POST /enroll/consent: trẻ đồng ý hoặc không. CHỈ khi đồng ý, máy chủ mới trả token thiết bị (một lần duy nhất),
 *      và máy lưu lại token đó. Chưa đồng ý thì không có token, nên máy không gửi được gì lên máy chủ.
 */
export default function RemotePairingFlow() {
  const remote = useRemote()
  const [claim, setClaim] = useState<Claim | null>(null)
  const [phase, setPhase] = useState<PairingPhase>(remote?.paired ? 'agreed' : 'code')
  const [error, setError] = useState<string | undefined>()
  const [busy, setBusy] = useState(false)

  const submitCode = async (code: string) => {
    setBusy(true)
    setError(undefined)
    try {
      setClaim(await api<Claim>('POST', '/enroll/claim', { body: { code, deviceFingerprint: deviceFingerprint() } }))
      setPhase('consent')
    } catch (e) {
      setError(e instanceof ApiError ? e.message : 'Không thực hiện được. Hãy thử lại.')
    } finally {
      setBusy(false)
    }
  }

  const consent = async (agree: boolean) => {
    if (!claim || !remote) return
    setBusy(true)
    setError(undefined)
    try {
      const reply = await api<Consent>('POST', '/enroll/consent', { body: { claimToken: claim.claimToken, agree } })
      if (reply.agreed && reply.refreshToken && reply.deviceId) {
        // Chỉ giữ token làm mới; token truy cập 15 phút do api() tự xin khi cần (đề F5.4).
        await remote.pair({ token: reply.refreshToken, deviceId: reply.deviceId })
        setPhase('agreed')
      } else {
        setPhase('declined')
      }
    } catch (e) {
      setError(e instanceof ApiError ? e.message : 'Không thực hiện được. Hãy thử lại.')
    } finally {
      setBusy(false)
    }
  }

  return (
    <PairingView
      phase={phase}
      deviceName={claim?.deviceName}
      collected={claim?.collected ?? []}
      notCollected={claim?.notCollected ?? []}
      codeError={error}
      busy={busy}
      onSubmitCode={(code) => void submitCode(code)}
      onConsent={(agree) => void consent(agree)}
      onReadPolicy={() => window.open('/chinh-sach', '_blank', 'noopener')}
      openClockTo="/may-tre"
    />
  )
}
