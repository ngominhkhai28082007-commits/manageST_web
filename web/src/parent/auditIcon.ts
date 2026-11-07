import { Archive, Ban, CalendarDays, CircleCheck, CircleX, Eye, Inbox, LayoutGrid, Plus, ScrollText, ShieldCheck, Trash2 } from 'lucide-react'
import type { LucideIcon } from 'lucide-react'

/** Icon và màu ô icon cho một dòng nhật ký, chọn theo tên hành động. Hành động lạ vẫn có icon dự phòng, không để trống. */
export function auditIcon(action: string): { icon: LucideIcon; tile: string } {
  if (action.startsWith('Xem')) return { icon: Eye, tile: 'bg-blue-soft text-blue-ink' }
  if (action.startsWith('Gửi yêu cầu')) return { icon: Inbox, tile: 'bg-yellow-soft text-yellow-ink' }
  if (action.startsWith('Từ chối')) return { icon: CircleX, tile: 'bg-pink-soft text-pink-ink' }
  if (action === 'Duyệt yêu cầu' || action.startsWith('Đồng ý')) return { icon: CircleCheck, tile: 'bg-accent-soft text-accent' }
  if (action === 'Cộng giờ') return { icon: Plus, tile: 'bg-accent-soft text-accent' }
  if (action === 'Đổi quota' || action === 'Đổi lịch tuần') return { icon: CalendarDays, tile: 'bg-orange-soft text-orange-ink' }
  if (action.startsWith('Đổi')) return { icon: LayoutGrid, tile: 'bg-orange-soft text-orange-ink' }
  if (action === 'Xóa dữ liệu cũ') return { icon: Archive, tile: 'bg-gray-soft text-muted' }
  if (action.startsWith('Xóa') || action === 'Gỡ app' || action === 'Gỡ thiết bị' || action === 'Máy trẻ đã xóa dữ liệu') {
    return { icon: Trash2, tile: 'bg-danger-soft text-danger' }
  }
  if (action.startsWith('Hủy')) return { icon: Ban, tile: 'bg-gray-soft text-muted' }
  if (action.includes('thu hồi') || action === 'Thu hồi đồng thuận') return { icon: ShieldCheck, tile: 'bg-pink-soft text-pink-ink' }
  if (action.includes('chính sách')) return { icon: ShieldCheck, tile: 'bg-gray-soft text-muted' }
  return { icon: ScrollText, tile: 'bg-gray-soft text-muted' }
}
