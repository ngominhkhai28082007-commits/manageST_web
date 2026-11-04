import { useEffect } from 'react'
import type { RefObject } from 'react'

/**
 * Đóng một popup khi bấm ra ngoài hoặc nhấn Esc.
 * `ignore` là nút bật/tắt popup: bấm vào nó thì để chính nút đó xử lý, nếu không popup sẽ đóng rồi mở lại ngay.
 */
export function useDismiss(
  open: boolean,
  inside: RefObject<HTMLElement | null>,
  onDismiss: () => void,
  ignore?: RefObject<HTMLElement | null>,
) {
  useEffect(() => {
    if (!open) return
    const onPointerDown = (e: PointerEvent) => {
      const target = e.target as Node
      if (inside.current?.contains(target) || ignore?.current?.contains(target)) return
      onDismiss()
    }
    const onKeyDown = (e: KeyboardEvent) => {
      if (e.key === 'Escape') onDismiss()
    }
    document.addEventListener('pointerdown', onPointerDown)
    document.addEventListener('keydown', onKeyDown)
    return () => {
      document.removeEventListener('pointerdown', onPointerDown)
      document.removeEventListener('keydown', onKeyDown)
    }
  }, [open, inside, ignore, onDismiss])
}
