import { X } from 'lucide-react'
import { useId } from 'react'
import type { ReactNode } from 'react'
import { useModalDialog } from '../components/ui/useModalDialog.ts'

type TitleBarProps = {
  title: string
  titleId?: string
  /** Có thì hiện nút Đóng. */
  onClose?: () => void
}

/**
 * Thanh tiêu đề kiểu Windows: tên app và nút đóng.
 * Chỉ có nút Đóng vì Thu nhỏ / Phóng to không làm gì trong bản bấm thử, và nút không làm gì thì không nên có.
 */
export function WindowTitleBar({ title, titleId, onClose }: TitleBarProps) {
  return (
    <div className="sticky top-0 z-10 flex h-11 items-center justify-between border-b border-line bg-primary-soft pr-2.5 pl-4 text-[13px] text-muted">
      <span id={titleId}>Giờ Xanh – {title}</span>
      {onClose && (
        <button
          type="button"
          onClick={onClose}
          aria-label="Đóng"
          className="grid size-8 place-items-center rounded-lg text-muted transition-[background-color,transform] duration-150 ease-out-strong hover:bg-surface active:scale-95"
        >
          <X className="size-4" aria-hidden />
        </button>
      )}
    </div>
  )
}

type Props = {
  title: string
  onClose: () => void
  children: ReactNode
  /** Chiều rộng cửa sổ, tính bằng px. */
  width?: number
}

/** Cửa sổ nổi trên máy của trẻ, mở như hộp thoại: nền phía sau mờ đi, Esc để đóng, focus trả về nơi đã mở. */
export function ChildWindow({ title, onClose, children, width = 660 }: Props) {
  const modal = useModalDialog(true, onClose)
  const titleId = useId()
  return (
    <dialog
      {...modal}
      aria-labelledby={titleId}
      style={{ width }}
      className="m-auto max-h-[calc(100vh-32px)] max-w-[calc(100%-32px)] overflow-y-auto rounded-2xl border border-axis bg-surface p-0 text-ink shadow-float backdrop:bg-ink/25 backdrop:animate-fade-in open:animate-dlg-in"
    >
      <WindowTitleBar title={title} titleId={titleId} onClose={onClose} />
      {children}
    </dialog>
  )
}
