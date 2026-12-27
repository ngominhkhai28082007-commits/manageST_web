import { CalendarDays, CircleCheck, CircleX, Coffee, Eye, LayoutGrid, ListChecks, Plus, ShieldCheck, Trash2 } from 'lucide-react'
import type { LucideIcon } from 'lucide-react'
import type { AuditEntry } from '../data/types.ts'

export type ParentActionView = {
  /** Câu nói với trẻ, xưng "bố mẹ". */
  text: string
  icon: LucideIcon
  /** Màu ô icon. */
  tile: string
  /** Chi tiết kèm theo nếu có (ví dụ "T7: 4 giờ → 5 giờ"). */
  detail?: string
}

const BLUE = 'bg-blue-soft text-blue-ink'
const GREEN = 'bg-accent-soft text-accent'
const ORANGE = 'bg-orange-soft text-orange-ink'
const PINK = 'bg-pink-soft text-pink-ink'
const RED = 'bg-danger-soft text-danger'

/**
 * Biến một dòng nhật ký của phụ huynh thành câu mà trẻ đọc được trong Màn hình minh bạch.
 * Mọi thứ phụ huynh làm với dữ liệu của trẻ đều phải có một câu ở đây (Quy định 4), nên hành động lạ vẫn có câu dự phòng.
 */
export function describeParentAction(entry: AuditEntry): ParentActionView {
  const detail = entry.detail && entry.detail !== '—' ? entry.detail : undefined
  switch (entry.action) {
    case 'Xem báo cáo':
      return { text: 'Bố mẹ xem Báo cáo', icon: Eye, tile: BLUE }
    case 'Xuất báo cáo':
      return { text: `Bố mẹ tải Báo cáo về máy${detail ? ` (${detail.split(' · ').slice(1).join(', ')})` : ''}`, icon: Eye, tile: BLUE }
    case 'Xem nhật ký truy cập':
      return { text: 'Bố mẹ xem Nhật ký truy cập', icon: Eye, tile: BLUE }
    case 'Duyệt yêu cầu':
      return { text: 'Bố mẹ duyệt một yêu cầu của bạn', icon: CircleCheck, tile: GREEN, detail }
    case 'Từ chối yêu cầu':
      return { text: 'Bố mẹ từ chối một yêu cầu của bạn', icon: CircleX, tile: PINK, detail }
    case 'Cộng giờ':
      return { text: 'Bố mẹ cộng thêm giờ cho bạn', icon: Plus, tile: GREEN, detail }
    case 'Đổi quota':
      return { text: 'Bố mẹ đổi quota', icon: CalendarDays, tile: ORANGE, detail }
    case 'Đổi lịch tuần':
      return { text: 'Bố mẹ đổi lịch tuần', icon: CalendarDays, tile: ORANGE, detail }
    case 'Đổi quy tắc ứng dụng':
      return { text: 'Bố mẹ đổi quy tắc ứng dụng', icon: LayoutGrid, tile: ORANGE, detail }
    case 'Đổi danh sách đường dẫn':
      return { text: 'Bố mẹ đổi danh sách đường dẫn bị chặn', icon: LayoutGrid, tile: ORANGE, detail }
    case 'Đổi danh sách tên miền':
      return { text: 'Bố mẹ đổi danh sách tên miền', icon: LayoutGrid, tile: ORANGE, detail }
    case 'Xóa toàn bộ dữ liệu':
      return { text: 'Bố mẹ xóa toàn bộ dữ liệu của bạn', icon: Trash2, tile: RED }
    case 'Xác nhận thu hồi':
      return { text: 'Bố mẹ xác nhận thu hồi đồng thuận', icon: ShieldCheck, tile: GREEN }
    case 'Thu hồi đồng thuận':
      return { text: 'Bố mẹ thu hồi đồng thuận', icon: ShieldCheck, tile: GREEN, detail }
    case 'Gỡ thiết bị':
      return { text: 'Bố mẹ gỡ một thiết bị khỏi tài khoản', icon: Trash2, tile: RED, detail }
    case 'Gỡ app bằng mật khẩu phụ huynh':
      return { text: 'Bố mẹ gỡ app trên máy của bạn bằng mật khẩu', icon: Trash2, tile: RED, detail }
    case 'Sửa thông tin trẻ':
      return { text: 'Bố mẹ sửa thông tin của bạn', icon: Eye, tile: BLUE, detail }
    case 'Giao nhiệm vụ':
      return { text: 'Bố mẹ giao cho bạn một nhiệm vụ', icon: ListChecks, tile: BLUE, detail }
    case 'Duyệt nhiệm vụ':
      return { text: 'Bố mẹ duyệt nhiệm vụ và cộng giờ cho bạn', icon: CircleCheck, tile: GREEN, detail }
    case 'Trả lại nhiệm vụ':
      return { text: 'Bố mẹ trả lại nhiệm vụ để bạn làm nốt', icon: ListChecks, tile: ORANGE, detail }
    case 'Hủy nhiệm vụ':
      return { text: 'Bố mẹ hủy một nhiệm vụ', icon: ListChecks, tile: PINK, detail }
    case 'Tạm nghỉ kiểm soát 2 giờ':
      return { text: 'Bố mẹ cho tạm nghỉ 2 giờ: không tính giới hạn thời gian', icon: Coffee, tile: GREEN, detail }
    case 'Kết thúc tạm nghỉ':
      return { text: 'Bố mẹ kết thúc tạm nghỉ', icon: Coffee, tile: ORANGE, detail }
    case 'Đồng ý ghép nối':
      return { text: 'Bố mẹ đồng ý ghép nối máy này', icon: ShieldCheck, tile: GREEN, detail }
    default:
      return { text: `Bố mẹ: ${entry.action.toLowerCase()}`, icon: Eye, tile: BLUE, detail }
  }
}
