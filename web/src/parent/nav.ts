import { CalendarDays, ChartColumn, Inbox, LayoutDashboard, LayoutGrid, ScrollText, ShieldCheck, Users } from 'lucide-react'
import type { LucideIcon } from 'lucide-react'

export type NavItem = {
  /** Đường dẫn con của /phu-huynh. */
  path: string
  label: string
  icon: LucideIcon
  /** Màu ô icon khi mục chưa được chọn. */
  tile: string
}

/** Thứ tự và tên đúng như menu trái trong bản thiết kế. "Thêm thiết bị" đi vào từ màn Trẻ em và thiết bị nên không có mục riêng. */
export const NAV_ITEMS: NavItem[] = [
  { path: 'tong-quan', label: 'Tổng quan', icon: LayoutDashboard, tile: 'bg-blue-soft text-blue-ink' },
  { path: 'tre-em', label: 'Trẻ em và thiết bị', icon: Users, tile: 'bg-pink-soft text-pink-ink' },
  { path: 'yeu-cau', label: 'Yêu cầu', icon: Inbox, tile: 'bg-yellow-soft text-yellow-ink' },
  { path: 'quota-lich', label: 'Quota và lịch tuần', icon: CalendarDays, tile: 'bg-accent-soft text-accent' },
  { path: 'ung-dung', label: 'Ứng dụng và tên miền', icon: LayoutGrid, tile: 'bg-orange-soft text-orange-ink' },
  { path: 'bao-cao', label: 'Báo cáo', icon: ChartColumn, tile: 'bg-blue-soft text-blue-ink' },
  { path: 'nhat-ky', label: 'Nhật ký truy cập', icon: ScrollText, tile: 'bg-gray-soft text-muted' },
  { path: 'chinh-sach', label: 'Cài đặt và đồng thuận', icon: ShieldCheck, tile: 'bg-gray-soft text-muted' },
]
