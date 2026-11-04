import { useEffect, useState } from 'react'
import { useBlocker } from 'react-router-dom'
import { Button } from '../components/ui/Button.tsx'
import { Dialog } from '../components/ui/Dialog.tsx'
import type { Policy } from '../data/types.ts'
import { useStore } from '../data/useStore.ts'

const same = (a: unknown, b: unknown): boolean => JSON.stringify(a) === JSON.stringify(b)

/**
 * Bản nháp của phần chính sách mà một màn đang sửa. Có ba điều cần đúng:
 * 1. Bản nháp giữ riêng cho từng trẻ, nên đổi trẻ ở thanh trên không làm mất thay đổi chưa lưu.
 * 2. Chưa sửa gì thì không có bản nháp, màn đọc thẳng dữ liệu đã lưu, nên thay đổi từ tab khác tự hiện ra.
 * 3. Còn bản nháp khác dữ liệu đã lưu thì chặn việc rời trang và tải lại trang (hỏi xác nhận).
 */
export function useDraftPolicy<D>(pick: (p: Policy) => D) {
  const { state } = useStore()
  const [drafts, setDrafts] = useState<Record<string, D>>({})

  const anyDirty = Object.entries(drafts).some(([id, d]) => {
    const saved = state.policies[id]
    return saved !== undefined && !same(d, pick(saved))
  })
  const blocker = useBlocker(anyDirty)

  useEffect(() => {
    if (!anyDirty) return
    const onBeforeUnload = (e: BeforeUnloadEvent) => e.preventDefault()
    window.addEventListener('beforeunload', onBeforeUnload)
    return () => window.removeEventListener('beforeunload', onBeforeUnload)
  }, [anyDirty])

  const viewOf = (childId: string, saved: Policy): D => drafts[childId] ?? pick(saved)
  const isDirty = (childId: string, saved: Policy): boolean => drafts[childId] !== undefined && !same(drafts[childId], pick(saved))
  const setDraft = (childId: string, saved: Policy, next: D | undefined) =>
    setDrafts((all) => {
      const { [childId]: _old, ...rest } = all
      // Sửa xong mà giống hệt bản đã lưu thì coi như chưa sửa gì.
      return next === undefined || same(next, pick(saved)) ? rest : { ...rest, [childId]: next }
    })

  const dialog = (
    <Dialog
      open={blocker.state === 'blocked'}
      onClose={() => blocker.reset?.()}
      title="Bạn có thay đổi chưa lưu"
      footer={
        <>
          <Button onClick={() => blocker.reset?.()}>Ở lại để lưu</Button>
          <Button
            variant="danger"
            onClick={() => {
              setDrafts({})
              blocker.proceed?.()
            }}
          >
            Bỏ thay đổi và rời đi
          </Button>
        </>
      }
    >
      Nếu rời khỏi màn này, các thay đổi chưa bấm “Lưu thay đổi” sẽ mất.
    </Dialog>
  )

  return { viewOf, isDirty, setDraft, dialog }
}
