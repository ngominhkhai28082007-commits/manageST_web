import { Ban, Check, X } from 'lucide-react'
import { cn } from '../../lib/cn.ts'
import type { Command, CommandState } from '../../data/types.ts'
import { Button } from './Button.tsx'

const STEPS = ['Đã gửi', 'Máy trẻ đã nhận', 'Đã áp dụng'] as const

/** Số nấc đã hoàn thành: sent 1, received 2, applied 3. */
const REACHED: Record<CommandState, number> = { sent: 1, received: 2, applied: 3, failed: 0, cancelled: 0 }

type Props = {
  command: Command
  /** Chỉ hiện nút Hủy khi lệnh còn ở nấc "Đã gửi" (máy trẻ chưa nhận). */
  onCancel?: () => void
  onRetry?: () => void
  /** Máy trẻ đang ngoại tuyến: lệnh nằm chờ, sẽ chạy khi máy online. */
  deviceOffline?: boolean
  /** Lần cuối máy báo về, đã định dạng sẵn ("20:25", "Hôm qua 21:10"). */
  deviceLastSeen?: string
}

function captionOf(command: Command, offline: boolean, lastSeen?: string): string {
  switch (command.state) {
    case 'sent':
      return offline
        ? `Máy của trẻ đang ngoại tuyến${lastSeen ? ` (lần cuối ${lastSeen})` : ''}. Lệnh sẽ chạy khi máy online.`
        : 'Đang gửi xuống máy của trẻ…'
    case 'received':
      return 'Máy của trẻ đã nhận, đang áp dụng…'
    case 'applied':
      return 'Đã áp dụng trên máy của trẻ.'
    case 'failed':
      return 'Không áp dụng được trên máy của trẻ. Bạn có thể gửi lại.'
    case 'cancelled':
      return 'Đã hủy lệnh này.'
  }
}

/** Ba nấc của một lệnh đi từ phụ huynh xuống máy trẻ. Mỗi nấc là một trạng thái thật trong dữ liệu, không phải hiệu ứng giả. */
export function CommandProgress({ command, onCancel, onRetry, deviceOffline = false, deviceLastSeen }: Props) {
  const { state } = command
  const reached = REACHED[state]
  const failed = state === 'failed'
  const caption = captionOf(command, deviceOffline, deviceLastSeen)

  if (state === 'cancelled') {
    return (
      <p className="flex items-center gap-2 text-[13px] text-muted">
        <Ban className="size-4 shrink-0" aria-hidden />
        {caption}
      </p>
    )
  }

  return (
    <div className="flex flex-col gap-2">
      <ol className="grid min-w-0 grid-cols-[auto_minmax(12px,1fr)_auto_minmax(12px,1fr)_auto] items-start sm:min-w-[290px] sm:grid-cols-[auto_minmax(24px,1fr)_auto_minmax(24px,1fr)_auto]">
        {STEPS.map((label, i) => {
          const done = i < reached
          const isFailedNode = failed && i === STEPS.length - 1
          return (
            <li key={label} className="contents">
              {i > 0 && (
                <span
                  aria-hidden
                  className={cn(
                    'mt-[7px] h-0 border-t-2 transition-colors duration-200',
                    i < reached ? 'border-accent' : 'border-dashed border-faint',
                  )}
                />
              )}
              <span
                className={cn(
                  'flex min-w-[60px] flex-col items-center gap-1.5 text-center text-xs sm:min-w-[76px]',
                  i === reached - 1 || isFailedNode ? 'font-bold text-ink' : 'text-muted',
                )}
              >
                <span
                  aria-hidden
                  className={cn(
                    'grid size-4 place-items-center rounded-full border-2 transition-colors duration-200',
                    done && 'border-accent bg-accent text-white',
                    isFailedNode && 'border-danger-solid bg-danger-solid text-white',
                    !done && !isFailedNode && 'border-faint bg-surface',
                  )}
                >
                  {done && <Check className="size-2.5" strokeWidth={4} />}
                  {isFailedNode && <X className="size-2.5" strokeWidth={4} />}
                </span>
                {isFailedNode ? 'Thất bại' : label}
                <span className="sr-only">{done ? '(xong)' : isFailedNode ? '' : '(chưa)'}</span>
              </span>
            </li>
          )
        })}
      </ol>
      <div className="flex flex-wrap items-center justify-between gap-2">
        <p role="status" className={cn('text-xs', failed ? 'font-semibold text-danger' : 'text-muted')}>
          {caption}
        </p>
        {state === 'sent' && onCancel && (
          <Button variant="ghost" size="sm" onClick={onCancel}>
            Hủy lệnh
          </Button>
        )}
        {failed && onRetry && (
          <Button variant="secondary" size="sm" onClick={onRetry}>
            Gửi lại
          </Button>
        )}
      </div>
    </div>
  )
}
