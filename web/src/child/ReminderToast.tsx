import { Bell, X } from 'lucide-react'
import type { Reminder } from '../data/selectors.ts'
import { dateOf, formatClock, shiftDays } from '../lib/time.ts'

type Props = {
  reminder: Reminder
  now: string
  onDismiss: () => void
  onOpenPolicy: () => void
}

/** Lời nhắc nhỏ ở góc dưới bên phải (kiểu thông báo Windows) khi sắp tới giờ khóa hoặc sắp hết quota. */
export function ReminderToast({ reminder, now, onDismiss, onOpenPolicy }: Props) {
  const lock = reminder.kind === 'lock'
  const unlockText =
    lock && reminder.unlockAt
      ? ` và mở lại lúc ${formatClock(reminder.unlockAt)}${dateOf(reminder.unlockAt) === shiftDays(dateOf(now), 1) ? ' sáng mai' : ''}`
      : ''

  return (
    <div
      role="status"
      className="fixed right-5 bottom-[68px] z-20 w-[380px] animate-pop origin-bottom-right rounded-2xl border border-axis bg-surface p-4 shadow-float"
    >
      <div className="flex items-start gap-3">
        <span className="grid size-10 shrink-0 place-items-center rounded-full bg-warning-soft text-warning">
          <Bell className="size-5" aria-hidden />
        </span>
        <div className="min-w-0 flex-1">
          <p className="text-[15px] font-bold">
            {lock ? `Còn ${reminder.minutes} phút nữa là tới ${reminder.name.toLowerCase()}` : `Còn ${reminder.minutes} phút nữa là hết quota hôm nay`}
          </p>
          <p className="mt-0.5 text-[13px] text-muted">
            {lock ? `Máy sẽ khóa lúc ${reminder.at}${unlockText}.` : 'Hết quota thì máy sẽ khóa tới khi sang ngày mới.'}
          </p>
          <p className="mt-1 text-xs text-faint">Nhớ lưu bài trước khi máy khóa.</p>
          <button type="button" onClick={onOpenPolicy} className="mt-2 rounded-md text-[13px] font-semibold text-primary underline underline-offset-4">
            Xem quy tắc
          </button>
        </div>
        <button
          type="button"
          onClick={onDismiss}
          aria-label="Ẩn lời nhắc"
          className="grid size-8 shrink-0 place-items-center rounded-lg text-muted transition-[background-color,transform] duration-150 ease-out-strong hover:bg-primary-soft active:scale-95"
        >
          <X className="size-4" aria-hidden />
        </button>
      </div>
    </div>
  )
}
