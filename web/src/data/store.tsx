import { useCallback, useEffect, useMemo, useState } from 'react'
import type { ReactNode } from 'react'
import type { Action } from './actions.ts'
import { commit, loadState, pickStorage, repairIfNeeded, STORAGE_KEY } from './persistence.ts'
import { hasRunnableCommand } from './selectors.ts'
import type { AppState } from './types.ts'
import { StoreContext } from './useStore.ts'

/** Mỗi bước của lệnh (Đã gửi, Máy trẻ đã nhận, Đã áp dụng) cách nhau 600ms. */
const COMMAND_STEP_MS = 600

/**
 * "Máy chủ giả" của bản bấm thử: giữ dữ liệu trong localStorage và đồng bộ giữa các tab.
 * Mở tab phụ huynh và tab máy của trẻ cạnh nhau, bấm bên này thì bên kia đổi theo.
 * Các hook đọc dữ liệu (useStore, useSelector) nằm ở useStore.ts.
 */
export function StoreProvider({ children }: { children: ReactNode }) {
  const [storage] = useState(pickStorage)
  const [state, setState] = useState<AppState>(() => {
    repairIfNeeded(storage)
    return loadState(storage)
  })

  const dispatch = useCallback(
    (action: Action) => {
      setState(commit(storage, action))
    },
    [storage],
  )

  // Tab khác ghi thì đọc lại.
  useEffect(() => {
    const onStorage = (e: StorageEvent) => {
      if (e.key === STORAGE_KEY || e.key === null) setState(loadState(storage))
    }
    window.addEventListener('storage', onStorage)
    return () => window.removeEventListener('storage', onStorage)
  }, [storage])

  // Đẩy các lệnh đang đi xuống máy trẻ, nhưng chỉ khi còn lệnh chưa xong và máy đang online.
  useEffect(() => {
    const timer = window.setInterval(() => {
      if (hasRunnableCommand(loadState(storage))) setState(commit(storage, { type: 'advanceCommands' }))
    }, COMMAND_STEP_MS)
    return () => window.clearInterval(timer)
  }, [storage])

  const value = useMemo(() => ({ state, dispatch }), [state, dispatch])
  return <StoreContext.Provider value={value}>{children}</StoreContext.Provider>
}
