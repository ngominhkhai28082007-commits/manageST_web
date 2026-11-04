import { X } from 'lucide-react'
import { useEffect, useId, useRef } from 'react'
import type { ReactNode } from 'react'

type Props = {
  open: boolean
  /** Gọi khi người dùng nhấn Esc, bấm nền tối hoặc nút đóng. Bên ngoài quyết định có đóng thật hay không. */
  onClose: () => void
  title: string
  children: ReactNode
  footer?: ReactNode
}

/**
 * Hộp thoại dùng thẻ <dialog> gốc của trình duyệt. showModal() lo sẵn ba việc khó:
 * khóa con trỏ bàn phím bên trong hộp, làm mờ phần còn lại và trả focus về nút đã mở khi đóng.
 */
export function Dialog({ open, onClose, title, children, footer }: Props) {
  const ref = useRef<HTMLDialogElement>(null)
  const titleId = useId()

  useEffect(() => {
    const el = ref.current
    if (!el) return
    if (open && !el.open) el.showModal()
    if (!open && el.open) el.close()
  }, [open])

  // Trang phía sau không cuộn được khi hộp đang mở.
  useEffect(() => {
    if (!open) return
    const html = document.documentElement
    const before = html.style.overflow
    html.style.overflow = 'hidden'
    return () => {
      html.style.overflow = before
    }
  }, [open])

  return (
    <dialog
      ref={ref}
      aria-labelledby={titleId}
      onCancel={(e) => {
        // Esc: để React quyết định đóng, đừng để trình duyệt tự đóng.
        e.preventDefault()
        onClose()
      }}
      onClick={(e) => {
        // Hộp không có padding nên chỉ khi bấm vào nền tối thì target mới là chính thẻ dialog.
        if (e.target === e.currentTarget) onClose()
      }}
      className="m-auto w-[480px] max-w-[calc(100%-32px)] rounded-dialog bg-surface p-0 text-ink shadow-float backdrop:bg-ink/50 backdrop:animate-fade-in open:animate-dlg-in"
    >
      {open && (
        <div className="flex flex-col gap-4 p-7">
          <header className="flex items-start justify-between gap-4">
            <h2 id={titleId} className="text-xl font-bold">
              {title}
            </h2>
            <button
              type="button"
              onClick={onClose}
              aria-label="Đóng"
              className="-m-2 grid size-10 shrink-0 place-items-center rounded-control text-muted transition-[background-color,transform] duration-150 ease-out-strong hover:bg-primary-soft active:scale-95"
            >
              <X className="size-5" aria-hidden />
            </button>
          </header>
          <div className="text-sm leading-relaxed text-muted">{children}</div>
          {footer && <footer className="mt-2 flex flex-wrap justify-end gap-2">{footer}</footer>}
        </div>
      )}
    </dialog>
  )
}
