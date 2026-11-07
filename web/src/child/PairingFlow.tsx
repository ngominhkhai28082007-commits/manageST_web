import { useState } from 'react'
import { COLLECTED, NOT_COLLECTED } from '../content/policy.ts'
import { useStore } from '../data/useStore.ts'
import { PairingView } from './PairingView.tsx'
import type { PairingPhase } from './PairingView.tsx'
import { ChildPolicyWindow } from './windows/ChildPolicyWindow.tsx'

const COLLECTED_TEXT = COLLECTED.map((item) => item.forChild)
const NOT_COLLECTED_TEXT = NOT_COLLECTED.map((item) => item.forChild)

const PHASE: Record<string, PairingPhase> = {
  waiting: 'code',
  'code-entered': 'consent',
  'child-agreed': 'agreed',
  'child-declined': 'declined',
}

/**
 * Bản "máy chủ giả" của màn ghép nối: mọi trạng thái đọc từ state.pairing, nên bố mẹ tạo mã mới ở tab kia
 * thì màn này thấy ngay. (Bản máy chủ thật nằm ở RemotePairingFlow.)
 */
export default function PairingFlow() {
  const { state, dispatch } = useStore()
  const [policyOpen, setPolicyOpen] = useState(false)

  const pairing = state.pairing
  const device = pairing ? state.devices.find((d) => d.id === pairing.deviceId) : undefined
  const phase: PairingPhase = pairing && device ? (PHASE[pairing.state] ?? 'none') : 'none'

  return (
    <>
      <PairingView
        phase={phase}
        deviceName={device?.name}
        collected={COLLECTED_TEXT}
        notCollected={NOT_COLLECTED_TEXT}
        codeError={pairing?.error}
        onSubmitCode={(code) => dispatch({ type: 'enterPairingCode', code })}
        onConsent={(agree) => dispatch({ type: 'childConsent', agree })}
        onReadPolicy={() => setPolicyOpen(true)}
        openClockTo={device ? `/may-tre?may=${device.id}` : '/may-tre'}
      />
      {policyOpen && device && <ChildPolicyWindow device={device} readOnly onClose={() => setPolicyOpen(false)} />}
    </>
  )
}
