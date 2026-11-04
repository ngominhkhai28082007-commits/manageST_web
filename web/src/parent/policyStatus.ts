import type { BadgeTone } from '../components/ui/Badge.tsx'
import { primaryDevice } from '../data/selectors.ts'
import type { AppState } from '../data/types.ts'

/**
 * Dòng trạng thái của chính sách ở thanh trên (màn Quota và màn Ứng dụng đều dùng).
 * Nó đọc lệnh `policy` mới nhất xuống máy trẻ nên nói đúng chuyện đang xảy ra: đang gửi, chờ máy online, hay đã áp dụng.
 */
export function describePolicyStatus(state: AppState, childId: string, dirty: boolean): { tone: BadgeTone; text: string } {
  if (dirty) return { tone: 'warning', text: 'Có thay đổi chưa lưu' }

  const device = primaryDevice(state, childId)
  if (!device) return { tone: 'neutral', text: 'Chưa có máy hoạt động · sẽ gửi khi ghép nối xong' }

  const name = state.children.find((c) => c.id === childId)?.name ?? 'trẻ'
  const command = state.commands.filter((c) => c.deviceId === device.id && c.kind === 'policy').at(-1)
  switch (command?.state) {
    case 'sent':
    case 'received':
      return device.status === 'offline'
        ? { tone: 'warning', text: `Đã lưu · chờ máy của ${name} online` }
        : { tone: 'primary', text: `Đã lưu · đang gửi xuống máy của ${name}` }
    case 'applied':
      return { tone: 'accent', text: `Đã áp dụng trên máy của ${name}` }
    case 'failed':
      return { tone: 'danger', text: `Máy của ${name} chưa nhận được` }
    default:
      return { tone: 'neutral', text: 'Đã lưu' }
  }
}
