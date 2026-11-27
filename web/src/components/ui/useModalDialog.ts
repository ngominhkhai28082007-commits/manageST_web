import { useEffect, useRef } from 'react'
import type { MouseEvent, SyntheticEvent } from 'react'

/**
 * Điều khiển một thẻ <dialog> gốc. showModal() của trình duyệt lo sẵn ba việc khó:
 * khóa con trỏ bàn phím bên trong hộp, làm mờ phần còn lại và trả focus về nút đã mở khi đóng.
 * Hook này chỉ nối `open` của React với thẻ, và cho phép React quyết định có đóng thật hay không.
 */
export function useModalDialog(open: boolean, onClose: () => void) {
  const ref = useRef<HTMLDialogElement>(null)

  useEffect(() => {
    const el = ref.current
    if (!el) return
    if (open && !el.open) {
      el.showModal()
      // `autoFocus` của React chạy lúc phần tử gắn vào, khi hộp còn đóng nên không focus được; ô nào cần focus ngay khi hộp mở thì đánh dấu data-autofocus.
      el.querySelector<HTMLElement>('[data-autofocus]')?.focus()
    }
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

  return {
    ref,
    // Esc: để React quyết định đóng, đừng để trình duyệt tự đóng.
    onCancel: (e: SyntheticEvent) => {
      e.preventDefault()
      onClose()
    },
    // Hộp không có padding nên chỉ khi bấm vào nền tối thì target mới là chính thẻ dialog.
    onClick: (e: MouseEvent<HTMLDialogElement>) => {
      if (e.target === e.currentTarget) onClose()
    },
  }
}
