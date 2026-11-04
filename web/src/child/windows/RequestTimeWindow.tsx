import { BookOpen, CircleCheck, Clock, Users } from 'lucide-react'
import { useState } from 'react'
import { Button } from '../../components/ui/Button.tsx'
import { Segmented } from '../../components/ui/Segmented.tsx'
import { TextField } from '../../components/ui/TextField.tsx'
import { MAX_GRANT, MIN_GRANT, digitsOnly, validateGrantMinutes } from '../../data/validation.ts'
import { useStore } from '../../data/useStore.ts'
import { ChildWindow } from '../ChildWindow.tsx'

type Props = {
  deviceId: string
  onClose: () => void
  /** Gửi xong thì chuyển sang cửa sổ trạng thái. */
  onSent: () => void
}

type Minutes = 15 | 30 | 60 | 'other'

const MINUTES = [
  { value: 15, label: '15 phút' },
  { value: 30, label: '30 phút' },
  { value: 60, label: '1 giờ' },
  { value: 'other', label: 'Khác...' },
] as const

const REASONS = [
  { value: 'Làm bài tập', label: 'Làm bài tập', icon: BookOpen },
  { value: 'Chưa xong bài học', label: 'Chưa xong bài học', icon: Clock },
  { value: 'Chơi cùng bạn', label: 'Chơi cùng bạn', icon: Users },
  { value: 'Khác', label: 'Khác' },
]

/** Cửa sổ "Xin thêm giờ". Lỗi chỉ hiện sau khi bấm Gửi lần đầu, để ô không đỏ ngay khi vừa mở. */
export function RequestTimeWindow({ deviceId, onClose, onSent }: Props) {
  const { dispatch } = useStore()
  const [choice, setChoice] = useState<Minutes>(30)
  const [other, setOther] = useState('')
  const [reason, setReason] = useState('Làm bài tập')
  const [note, setNote] = useState('')
  const [submitted, setSubmitted] = useState(false)

  const minutesError = choice === 'other' ? validateGrantMinutes(other) : null
  const reasonError = reason === 'Khác' && !note.trim() ? 'Hãy viết lý do cho bố mẹ.' : null

  const send = () => {
    setSubmitted(true)
    if (minutesError || reasonError) return
    const minutes = choice === 'other' ? Number(other) : choice
    dispatch({
      type: 'sendTimeRequest',
      deviceId,
      minutes,
      reason: reason === 'Khác' ? note.trim() : reason,
      ...(reason !== 'Khác' && note.trim() ? { note: note.trim() } : {}),
    })
    onSent()
  }

  return (
    <ChildWindow title="Xin thêm giờ" onClose={onClose}>
      <div className="flex flex-col gap-3.5 px-8 py-7">
        <h2 className="text-lg font-bold">Bạn muốn xin thêm bao lâu?</h2>
        <Segmented variant="pills" aria-label="Số phút xin thêm" options={[...MINUTES]} value={choice} onChange={setChoice} />
        {choice === 'other' && (
          <TextField
            label="Số phút bạn muốn xin"
            inputMode="numeric"
            autoFocus
            value={other}
            onChange={(e) => setOther(digitsOnly(e.target.value))}
            error={submitted ? (minutesError ?? undefined) : undefined}
            hint={`Từ ${MIN_GRANT} đến ${MAX_GRANT} phút.`}
            className="max-w-[220px]"
          />
        )}

        <h2 className="mt-2.5 text-lg font-bold">Lý do</h2>
        <Segmented variant="pills" aria-label="Lý do xin thêm giờ" options={REASONS} value={reason} onChange={setReason} />
        <div className="flex flex-col gap-1.5">
          <textarea
            value={note}
            onChange={(e) => setNote(e.target.value)}
            maxLength={200}
            placeholder={reason === 'Khác' ? 'Viết lý do cho bố mẹ' : 'Viết thêm cho bố mẹ (không bắt buộc)'}
            aria-label="Lời nhắn cho bố mẹ"
            aria-invalid={submitted && reasonError ? true : undefined}
            className="mt-1.5 h-24 w-full resize-none rounded-control border border-axis bg-surface px-3.5 py-3 text-sm placeholder:text-faint focus:border-primary"
          />
          {submitted && reasonError && <p className="text-xs font-semibold text-danger">{reasonError}</p>}
        </div>

        <p className="flex items-center gap-2 text-[13px] text-muted">
          <CircleCheck className="size-[18px] shrink-0 text-aqua" aria-hidden />
          Bố mẹ sẽ nhận được yêu cầu ngay khi bạn bấm gửi.
        </p>

        <div className="mt-1.5 flex justify-between">
          <Button className="min-w-[110px]" onClick={onClose}>
            Hủy
          </Button>
          <Button variant="primary" className="min-w-[140px]" onClick={send}>
            Gửi yêu cầu
          </Button>
        </div>
      </div>
    </ChildWindow>
  )
}
