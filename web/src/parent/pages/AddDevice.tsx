import { Check, X } from 'lucide-react'
import { useState } from 'react'
import { useNavigate, useSearchParams } from 'react-router-dom'
import { Button } from '../../components/ui/Button.tsx'
import { Card } from '../../components/ui/Card.tsx'
import { LinkButton } from '../../components/ui/LinkButton.tsx'
import { Segmented } from '../../components/ui/Segmented.tsx'
import { Stepper } from '../../components/ui/Stepper.tsx'
import { TextField } from '../../components/ui/TextField.tsx'
import { COLLECTED, COLLECTED_NOTE, NOT_COLLECTED } from '../../content/policy.ts'
import type { Device } from '../../data/types.ts'
import { digitsOnly, validateBirthYear, validateChildName, validateDeviceName } from '../../data/validation.ts'
import { useStore } from '../../data/useStore.ts'
import { dateOf, formatClock } from '../../lib/time.ts'
import { Topbar } from '../Topbar.tsx'
import { PairingStep } from './PairingStep.tsx'

const STEPS = ['Thông tin trẻ', 'Đồng thuận', 'Ghép nối', 'Hoàn tất']

type Phase = 'info' | 'consent' | 'pairing'
const PHASE_INDEX: Record<Phase, number> = { info: 0, consent: 1, pairing: 2 }

/** Thêm thiết bị theo 4 bước. Bước 3 và 4 chạy thật giữa hai tab: phụ huynh tạo mã, máy trẻ nhập mã và đồng ý. */
export default function AddDevice() {
  const { state, dispatch } = useStore()
  const navigate = useNavigate()
  const [params] = useSearchParams()

  // Vào từ "Xem mã ghép nối" thì nhảy thẳng tới bước 3 của máy đó.
  const resumeId = params.get('may')
  const resume = resumeId ? state.devices.find((d) => d.id === resumeId && d.status === 'pending') : undefined

  const wantsNew = params.get('tre') === 'moi'
  const existingFromUrl = state.children.find((c) => c.id === params.get('tre'))
  const initialChild = wantsNew ? 'new' : (existingFromUrl?.id ?? state.children.find((c) => c.id === state.selectedChildId)?.id ?? 'new')

  const [phase, setPhase] = useState<Phase>(resume ? 'pairing' : 'info')
  const [childChoice, setChildChoice] = useState<string>(initialChild)
  const [name, setName] = useState('')
  const [year, setYear] = useState('')
  const [deviceName, setDeviceName] = useState('')
  const [os, setOs] = useState<Device['os']>('Windows 11')
  const [agreed, setAgreed] = useState(false)
  const [submitted, setSubmitted] = useState(false)

  const thisYear = Number(dateOf(state.now).slice(0, 4))
  const existing = state.children.find((c) => c.id === childChoice)
  const effectiveName = existing ? existing.name : name
  const effectiveYear = existing ? String(existing.birthYear) : year

  const errors = {
    name: validateChildName(effectiveName),
    year: validateBirthYear(effectiveYear, thisYear),
    device: validateDeviceName(deviceName),
  }

  // Máy đang ghép nối: máy được mở lại từ "Xem mã ghép nối", hoặc máy vừa được tạo (state.pairing luôn trỏ vào máy mới nhất).
  const pairing = state.pairing
  const activeDeviceId = phase === 'pairing' ? (resume?.id ?? pairing?.deviceId) : undefined
  const paired = activeDeviceId !== undefined && pairing?.deviceId === activeDeviceId && pairing.state === 'child-agreed'
  const pairedDevice = paired ? state.devices.find((d) => d.id === activeDeviceId) : undefined
  const pairedChild = pairedDevice ? state.children.find((c) => c.id === pairedDevice.childId) : undefined

  const goConsent = () => {
    setSubmitted(true)
    if (errors.name || errors.year || errors.device) return
    setPhase('consent')
  }

  const startPairing = () => {
    dispatch({
      type: 'startPairing',
      ...(existing ? { childId: existing.id } : {}),
      childName: effectiveName.trim(),
      birthYear: Number(effectiveYear),
      deviceName: deviceName.trim(),
      os,
    })
    setPhase('pairing')
  }

  const cancel = () => {
    if (state.pairing && state.pairing.deviceId === activeDeviceId) dispatch({ type: 'cancelPairing' })
    navigate('/phu-huynh/tre-em')
  }

  return (
    <>
      <Topbar title="Thêm thiết bị cho trẻ" />
      <Stepper steps={STEPS} current={paired ? STEPS.length : PHASE_INDEX[phase]} />

      {phase === 'info' && (
        <Card className="flex max-w-[660px] flex-col gap-4">
          <div>
            <h2 className="text-xl font-bold">Thông tin của trẻ</h2>
            <p className="mt-0.5 text-[13px] text-muted">Nhập thông tin cơ bản. Bạn có thể sửa lại sau.</p>
          </div>

          <div className="flex flex-col gap-1.5">
            <span className="text-[13px] font-semibold">Máy này dành cho</span>
            <Segmented
              variant="pills"
              aria-label="Chọn trẻ"
              value={childChoice}
              onChange={setChildChoice}
              options={[...state.children.map((c) => ({ value: c.id, label: c.name })), { value: 'new', label: 'Trẻ mới' }]}
            />
          </div>

          <TextField
            label="Tên của trẻ"
            value={effectiveName}
            disabled={existing !== undefined}
            onChange={(e) => setName(e.target.value)}
            maxLength={30}
            placeholder="Ví dụ: Bé Na"
            error={submitted ? (errors.name ?? undefined) : undefined}
          />
          <TextField
            label="Năm sinh"
            inputMode="numeric"
            value={effectiveYear}
            disabled={existing !== undefined}
            onChange={(e) => setYear(digitsOnly(e.target.value).slice(0, 4))}
            placeholder="Ví dụ: 2016"
            error={submitted ? (errors.year ?? undefined) : undefined}
          />
          <TextField
            label="Tên thiết bị"
            value={deviceName}
            onChange={(e) => setDeviceName(e.target.value)}
            maxLength={40}
            placeholder="Ví dụ: Máy tính của Na"
            hint="Tên này hiện trên máy của trẻ và trên dashboard của bạn."
            error={submitted ? (errors.device ?? undefined) : undefined}
          />
          <div className="flex flex-col gap-1.5">
            <span className="text-[13px] font-semibold">Hệ điều hành</span>
            <Segmented
              variant="pills"
              aria-label="Hệ điều hành"
              value={os}
              onChange={setOs}
              options={[
                { value: 'Windows 10', label: 'Windows 10' },
                { value: 'Windows 11', label: 'Windows 11' },
              ]}
            />
            <span className="text-xs text-faint">Hiện hỗ trợ máy tính Windows.</span>
          </div>

          <div className="mt-1 flex justify-between gap-3">
            <LinkButton to="/phu-huynh/tre-em" className="min-w-[110px]">
              Hủy
            </LinkButton>
            <Button variant="primary" className="min-w-[140px]" onClick={goConsent}>
              Tiếp tục
            </Button>
          </div>
        </Card>
      )}

      {phase === 'consent' && (
        <>
          <div className="flex flex-wrap items-stretch gap-4">
            <Card title="Dữ liệu mà app thu thập" className="relative flex-[1.9_1_520px] max-lg:overflow-x-auto">
              <div className="grid min-w-[480px] grid-cols-[minmax(0,1fr)_minmax(0,1.2fr)_150px] gap-3 pb-2 text-xs font-semibold text-faint">
                <span>Dữ liệu</span>
                <span>Dùng để làm gì</span>
                <span>Ai xem được</span>
              </div>
              {COLLECTED.map((item) => (
                <div key={item.name} className="grid min-w-[480px] grid-cols-[minmax(0,1fr)_minmax(0,1.2fr)_150px] items-center gap-3 border-t border-line py-2.5 text-sm">
                  <span className="font-medium">{item.name}</span>
                  <span className="text-muted">{item.purpose}</span>
                  <span>
                    <span className="inline-flex h-[26px] items-center rounded-full bg-blue-soft px-2.5 text-xs font-semibold text-blue-ink">Phụ huynh và trẻ</span>
                  </span>
                </div>
              ))}
              <p className="mt-2 text-xs text-faint">{COLLECTED_NOTE}</p>
            </Card>
            <Card title="App KHÔNG thu thập" className="flex-[1_1_280px]">
              <ul className="flex flex-col">
                {NOT_COLLECTED.map((item) => (
                  <li key={item.name} className="flex items-center gap-2.5 py-1.5 text-sm">
                    <span className="grid size-6 shrink-0 place-items-center rounded-full bg-danger-soft text-danger">
                      <X className="size-3.5" strokeWidth={2.6} aria-hidden />
                    </span>
                    {item.name}
                  </li>
                ))}
              </ul>
            </Card>
          </div>

          <Card title="Xác nhận của phụ huynh">
            <label className="flex items-center gap-2.5 text-sm">
              <input type="checkbox" checked={agreed} onChange={(e) => setAgreed(e.target.checked)} className="size-5 accent-primary" />
              Tôi đã đọc và đồng ý với Chính sách và quyền riêng tư.
            </label>
            <LinkButton to="/phu-huynh/chinh-sach" target="_blank" rel="noreferrer" variant="ghost" size="sm" className="mt-2 ml-7 underline">
              Đọc toàn bộ Chính sách
            </LinkButton>
          </Card>

          <div className="flex flex-wrap items-center justify-between gap-3">
            <Button onClick={() => setPhase('info')}>Quay lại</Button>
            <div className="flex items-center gap-4">
              {!agreed && <span className="text-[13px] text-faint">Cần đồng ý để tiếp tục.</span>}
              <Button variant="primary" disabled={!agreed} onClick={startPairing}>
                Tôi đồng ý, tạo mã ghép nối
              </Button>
            </div>
          </div>
        </>
      )}

      {phase === 'pairing' && !paired && activeDeviceId && <PairingStep deviceId={activeDeviceId} onCancel={cancel} />}

      {paired && pairedDevice && pairedChild && (
        <>
          <div className="flex flex-wrap items-stretch gap-4">
            <Card className="flex-[1.8_1_460px]">
              <div className="flex items-center gap-[18px] border-b border-line pb-[18px]">
                <span className="grid size-[76px] shrink-0 place-items-center rounded-full bg-accent text-white">
                  <Check className="size-[38px]" strokeWidth={2.6} aria-hidden />
                </span>
                <div>
                  <h2 className="text-2xl font-bold">Đã ghép nối thành công</h2>
                  <p className="mt-0.5 text-sm text-muted">Máy của {pairedChild.name} đã sẵn sàng.</p>
                </div>
              </div>
              <dl className="grid grid-cols-[150px_minmax(0,1fr)] items-center gap-x-4 gap-y-3.5 pt-[18px] text-sm">
                <dt className="text-muted">Thiết bị</dt>
                <dd className="font-semibold">
                  {pairedDevice.name} · {pairedDevice.os}
                </dd>
                <dt className="text-muted">Phụ huynh đồng ý</dt>
                <dd className="font-semibold tabular-nums">{pairedDevice.consent.parentAt ? formatClock(pairedDevice.consent.parentAt) : '—'}</dd>
                <dt className="text-muted">Trẻ đồng ý</dt>
                <dd className="font-semibold tabular-nums">{pairedDevice.consent.childAt ? formatClock(pairedDevice.consent.childAt) : '—'}</dd>
                <dt className="text-muted">Trạng thái</dt>
                <dd>
                  <span className="inline-flex h-[26px] items-center gap-1.5 rounded-full bg-accent-soft px-2.5 text-xs font-semibold text-accent">
                    <i className="size-2 rounded-full bg-current" aria-hidden />
                    Đã kết nối
                  </span>
                </dd>
              </dl>
            </Card>
            <Card title="Bước tiếp theo" className="flex-[1_1_280px]">
              <ol className="flex flex-col">
                {[
                  ['Đặt quota và lịch tuần', 'bg-accent-soft text-accent'],
                  ['Chọn ứng dụng và tên miền', 'bg-orange-soft text-orange-ink'],
                  ['Cho trẻ xem Màn hình minh bạch', 'bg-blue-soft text-blue-ink'],
                ].map(([text, tile], i) => (
                  <li key={text} className="flex items-center gap-3 py-2.5 text-sm">
                    <span className={`grid size-[34px] shrink-0 place-items-center rounded-full font-bold ${tile}`}>{i + 1}</span>
                    {text}
                  </li>
                ))}
              </ol>
            </Card>
          </div>
          <div className="flex flex-wrap gap-3">
            <Button
              variant="primary"
              className="min-w-[230px]"
              onClick={() => {
                dispatch({ type: 'selectChild', childId: pairedChild.id })
                navigate('/phu-huynh/quota-lich')
              }}
            >
              Đặt quota và lịch tuần
            </Button>
            <Button
              onClick={() => {
                dispatch({ type: 'selectChild', childId: pairedChild.id })
                navigate('/phu-huynh/tong-quan')
              }}
            >
              Về Tổng quan
            </Button>
          </div>
        </>
      )}
    </>
  )
}
