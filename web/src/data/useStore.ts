import { createContext, useContext } from 'react'
import type { Action } from './actions.ts'
import type { AppState } from './types.ts'

export type Store = {
  state: AppState
  dispatch: (action: Action) => void
}

export const StoreContext = createContext<Store | null>(null)

export function useStore(): Store {
  const store = useContext(StoreContext)
  if (!store) throw new Error('useStore phải được dùng bên trong <StoreProvider>.')
  return store
}

/** Đọc một phần dữ liệu qua một hàm chọn (selector). */
export function useSelector<T>(select: (state: AppState) => T): T {
  return select(useStore().state)
}
