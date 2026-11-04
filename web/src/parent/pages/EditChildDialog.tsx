import { useState } from 'react'
import { Button } from '../../components/ui/Button.tsx'
import { Dialog } from '../../components/ui/Dialog.tsx'
import { TextField } from '../../components/ui/TextField.tsx'
import type { Child } from '../../data/types.ts'
import { digitsOnly, validateBirthYear, validateChildName } from '../../data/validation.ts'

type Props = {
  child: Child
  /** Năm hiện tại theo đồng hồ giả lập, để chặn năm sinh ở tương lai. */
  currentYear: number
  onSave: (name: string, birthYear: number) => void
  onClose: () => void
}

export function EditChildDialog({ child, currentYear, onSave, onClose }: Props) {
  const [name, setName] = useState(child.name)
  const [year, setYear] = useState(String(child.birthYear))
  const [submitted, setSubmitted] = useState(false)

  const nameError = validateChildName(name)
  const yearError = validateBirthYear(year, currentYear)

  const save = () => {
    setSubmitted(true)
    if (nameError || yearError) return
    onSave(name.trim(), Number(year))
  }

  return (
    <Dialog
      open
      onClose={onClose}
      title="Sửa thông tin của trẻ"
      footer={
        <>
          <Button onClick={onClose}>Hủy</Button>
          <Button variant="primary" onClick={save}>
            Lưu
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
        <TextField label="Tên của trẻ" value={name} onChange={(e) => setName(e.target.value)} maxLength={30} autoFocus error={submitted ? (nameError ?? undefined) : undefined} />
        <TextField
          label="Năm sinh"
          inputMode="numeric"
          value={year}
          onChange={(e) => setYear(digitsOnly(e.target.value).slice(0, 4))}
          error={submitted ? (yearError ?? undefined) : undefined}
        />
        <p className="text-xs text-faint">Tên mới sẽ hiện trên máy của trẻ và được ghi vào nhật ký để trẻ thấy.</p>
      </form>
    </Dialog>
  )
}
