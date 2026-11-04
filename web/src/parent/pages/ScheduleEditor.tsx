import { TriangleAlert } from 'lucide-react'
import { useState } from 'react'
import { Button } from '../../components/ui/Button.tsx'
import { Dialog } from '../../components/ui/Dialog.tsx'
import { Segmented } from '../../components/ui/Segmented.tsx'
import { TextField } from '../../components/ui/TextField.tsx'
import { isScheduleOverlap } from '../../data/schedule.ts'
import type { Schedule } from '../../data/types.ts'
import type { DayKey } from '../../lib/time.ts'
import { DayPicker } from './DayDots.tsx'

type Props = {
  /** Khung giờ đang sửa, hoặc null nếu là thêm mới. */
  initial: Schedule | null
  /** Các khung giờ hiện có (để cảnh báo chồng giờ). */
  existing: Schedule[]
  onSave: (schedule: Omit<Schedule, 'id'>) => void
  onClose: () => void
}

const TIME = /^\d{2}:\d{2}$/

/** Hộp thoại thêm hoặc sửa một khung giờ. Chồng giờ chỉ cảnh báo, không chặn: có khi phụ huynh cố ý. */
export function ScheduleEditor({ initial, existing, onSave, onClose }: Props) {
  const [name, setName] = useState(initial?.name ?? '')
  const [kind, setKind] = useState<Schedule['kind']>(initial?.kind ?? 'lock')
  const [from, setFrom] = useState(initial?.from ?? '21:00')
  const [to, setTo] = useState(initial?.to ?? '07:00')
  const [days, setDays] = useState<DayKey[]>(initial?.days ?? [])
  const [submitted, setSubmitted] = useState(false)

  const errors = {
    name: name.trim() ? null : 'Nhập tên khung giờ.',
    time: !TIME.test(from) || !TIME.test(to) ? 'Nhập đủ giờ bắt đầu và giờ kết thúc.' : from === to ? 'Giờ bắt đầu và giờ kết thúc không được giống nhau.' : null,
    days: days.length > 0 ? null : 'Chọn ít nhất một ngày.',
  }
  const hasError = Object.values(errors).some(Boolean)

  const candidate: Schedule = { id: initial?.id ?? '__new__', name, kind, from, to, days }
  const overlaps = errors.time || errors.days ? [] : existing.filter((s) => s.id !== candidate.id && isScheduleOverlap(candidate, s))

  const save = () => {
    setSubmitted(true)
    if (hasError) return
    onSave({ name: name.trim(), kind, from, to, days })
  }

  return (
    <Dialog
      open
      onClose={onClose}
      title={initial ? 'Sửa khung giờ' : 'Thêm khung giờ'}
      footer={
        <>
          <Button onClick={onClose}>Hủy</Button>
          <Button variant="primary" onClick={save}>
            Lưu khung giờ
          </Button>
        </>
      }
    >
      <form
        className="flex flex-col gap-4 text-ink"
        onSubmit={(e) => {
          e.preventDefault()
          save()
        }}
      >
        <TextField
          label="Tên khung giờ"
          value={name}
          onChange={(e) => setName(e.target.value)}
          maxLength={40}
          autoFocus
          placeholder="Ví dụ: Giờ ngủ ngày thường"
          error={submitted ? (errors.name ?? undefined) : undefined}
        />
        <div className="flex flex-col gap-1.5">
          <span className="text-[13px] font-semibold">Loại</span>
          <Segmented
            aria-label="Loại khung giờ"
            value={kind}
            onChange={setKind}
            options={[
              { value: 'lock', label: 'Khóa máy' },
              { value: 'block-games', label: 'Chặn trò chơi' },
            ]}
          />
        </div>
        <div className="grid grid-cols-2 gap-3">
          <TextField label="Từ" type="time" value={from} onChange={(e) => setFrom(e.target.value)} />
          <TextField label="Đến" type="time" value={to} onChange={(e) => setTo(e.target.value)} />
        </div>
        {submitted && errors.time && <p className="-mt-2 text-xs font-semibold text-danger">{errors.time}</p>}
        <p className="-mt-2 text-xs text-faint">Giờ kết thúc nhỏ hơn giờ bắt đầu nghĩa là khung đi qua nửa đêm (ví dụ 21:00 đến 07:00).</p>
        <div className="flex flex-col gap-1.5">
          <span className="text-[13px] font-semibold">Áp dụng vào các ngày</span>
          <DayPicker value={days} onChange={setDays} />
          {submitted && errors.days && <p className="text-xs font-semibold text-danger">{errors.days}</p>}
        </div>
        {overlaps.length > 0 && (
          <p role="status" className="flex items-start gap-2 rounded-control bg-warning-soft px-3 py-2.5 text-[13px] text-warning">
            <TriangleAlert className="mt-0.5 size-4 shrink-0" aria-hidden />
            Khung giờ này chồng lên: {overlaps.map((s) => `“${s.name}”`).join(', ')}. Vẫn lưu được, nhưng bạn nên kiểm tra lại.
          </p>
        )}
      </form>
    </Dialog>
  )
}
