import { X } from 'lucide-react'
import { useId } from 'react'
import type { ReactNode } from 'react'
import { cn } from '../../lib/cn.ts'
import { useModalDialog } from './useModalDialog.ts'

type Props = {
  open: boolean
  /** Gọi khi người dùng nhấn Esc, bấm nền tối hoặc nút đóng. Bên ngoài quyết định có đóng thật hay không. */
  onClose: () => void
  title: string
  children: ReactNode
  footer?: ReactNode
  /** Hộp rộng cho nội dung nhiều cột (ví dụ bản xem trước Màn hình minh bạch). */
  wide?: boolean
}

export function Dialog({ open, onClose, title, children, footer, wide = false }: Props) {
  const modal = useModalDialog(open, onClose)
  const titleId = useId()

  return (
    <dialog
      {...modal}
      aria-labelledby={titleId}
      className={cn(
        'm-auto max-h-[calc(100vh-32px)] max-w-[calc(100%-32px)] overflow-y-auto rounded-dialog bg-surface p-0 text-ink shadow-float backdrop:bg-ink/50 backdrop:animate-fade-in open:animate-dlg-in',
        wide ? 'w-[1040px]' : 'w-[480px]',
      )}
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
