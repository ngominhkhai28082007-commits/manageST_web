import { Lock, Moon } from 'lucide-react'
import { Button } from '../components/ui/Button.tsx'
import type { LockInfo } from '../data/selectors.ts'
import { dateOf, formatClock, formatDate, formatDuration, shiftDays } from '../lib/time.ts'

type Props = {
  lock: LockInfo
  now: string
  used: number
  quota: number
  /** Tên khung giờ khóa đang hiệu lực ("Giờ ngủ ngày thường"), nếu có. */
  scheduleName?: string
  /** Chỉ cho xin thêm giờ khi hết quota. Đang tới giờ ngủ thì thêm giờ cũng không mở được máy. */
  canRequest: boolean
  hasPendingRequest: boolean
  onRequestTime: () => void
  onOpenStatus: () => void
  onOpenTransparency: () => void
}

/** "07:00 sáng mai", "21:30 hôm nay", hoặc kèm ngày nếu còn xa hơn. */
function whenLabel(unlockAt: string, now: string): string {
  const clock = formatClock(unlockAt)
  const day = dateOf(unlockAt)
  if (day === dateOf(now)) return `${clock} hôm nay`
  if (day === shiftDays(dateOf(now), 1)) return `${clock} sáng mai`
  return `${clock} ngày ${formatDate(unlockAt)}`
}

/**
 * Màn hình khóa toàn màn (trừ thanh tác vụ, nên biểu tượng đồng hồ vẫn hiện). Không phải "bắt trẻ im lặng":
 * luôn nói rõ vì sao bị khóa, khi nào mở lại, và vẫn cho xin thêm giờ hoặc xem Màn hình minh bạch.
 */
export function TimeUpScreen({ lock, now, used, quota, scheduleName, canRequest, hasPendingRequest, onRequestTime, onOpenStatus, onOpenTransparency }: Props) {
  const byQuota = lock.reason === 'quota'
  const byParent = lock.reason === 'parent'
  const Icon = byQuota || byParent ? Lock : Moon

  return (
    <div role="alertdialog" aria-modal="false" aria-labelledby="timeup-title" className="fixed inset-x-0 top-0 bottom-[52px] z-[15] grid place-items-center bg-canvas/95 p-6">
      <section className="flex w-[420px] max-w-full flex-col items-center gap-3 rounded-[20px] border border-line bg-surface px-7 pt-8 pb-7 text-center shadow-float">
        <span className={`grid size-[84px] place-items-center rounded-full ${byQuota || byParent ? 'bg-warning-soft text-warning' : 'bg-primary-soft text-primary'}`}>
          <Icon className="size-10" aria-hidden />
        </span>
        <h1 id="timeup-title" className="mt-1 text-[26px] font-bold tracking-tight">
          {byParent ? 'Bố mẹ đã khóa máy' : byQuota ? 'Đã hết giờ hôm nay' : 'Đã tới giờ ngủ'}
        </h1>
        <p className="text-sm text-muted">
          {byParent
            ? 'Bố mẹ vừa khóa máy này từ xa.'
            : byQuota
            ? quota > 0
              ? `Bạn đã dùng hết ${formatDuration(quota)} của hôm nay.`
              : 'Hôm nay bố mẹ chưa cho dùng máy.'
            : `Máy đang khóa theo lịch của bố mẹ${scheduleName ? ` (${scheduleName})` : ''}.`}
        </p>

        <div className="w-full rounded-xl bg-gray-soft px-4 py-3.5 text-left text-[13px] text-muted">
          <b className="block text-sm text-ink">Vì sao máy bị khóa?</b>
          {byParent ? (
            <span className="mt-1 block">Việc khóa máy có ghi trong nhật ký. Bạn xem được trong Màn hình minh bạch.</span>
          ) : byQuota ? (
            <span className="mt-1 block tabular-nums">
              Đã dùng: {formatDuration(used)} · Quota hôm nay: {formatDuration(quota)}
            </span>
          ) : (
            <span className="mt-1 block">Đây là khung giờ nghỉ do bố mẹ đặt. Bạn thấy đúng quy tắc này trong Chính sách.</span>
          )}
          <span className="mt-1 block font-semibold text-ink">
            {lock.unlockAt === null ? 'Máy mở lại khi bố mẹ mở khóa.' : `Máy mở lại lúc ${whenLabel(lock.unlockAt, now)}.`}
          </span>
        </div>

        <div className="mt-1 flex w-full flex-col gap-2">
          {canRequest &&
            (hasPendingRequest ? (
              <Button variant="primary" onClick={onOpenStatus}>
                Xem yêu cầu đang chờ
              </Button>
            ) : (
              <Button variant="primary" onClick={onRequestTime}>
                Xin thêm giờ
              </Button>
            ))}
          <Button onClick={onOpenTransparency}>Màn hình minh bạch</Button>
        </div>
      </section>
    </div>
  )
}
