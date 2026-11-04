import { useSearchParams } from 'react-router-dom'
import type { Child, Device } from '../data/types.ts'
import { useStore } from '../data/useStore.ts'

/** Máy mặc định của bản bấm thử: "Máy tính của An". Thêm `?may=<id>` vào địa chỉ để mở máy khác (ví dụ máy vừa ghép nối). */
export const DEFAULT_CHILD_DEVICE = 'device-an-pc'

/** Máy mà tab này đang giả lập, và đứa trẻ đang dùng nó. Trả null nếu máy đã bị xóa khỏi dữ liệu. */
export function useChildDevice(): { device: Device; child: Child } | null {
  const { state } = useStore()
  const [params] = useSearchParams()
  const id = params.get('may') ?? DEFAULT_CHILD_DEVICE
  const device = state.devices.find((d) => d.id === id)
  const child = device && state.children.find((c) => c.id === device.childId)
  return device && child ? { device, child } : null
}
