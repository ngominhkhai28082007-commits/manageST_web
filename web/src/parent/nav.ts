import { CalendarDays, ChartColumn, Inbox, KeyRound, LayoutDashboard, LayoutGrid, ScrollText, ShieldCheck, Users } from 'lucide-react'
import type { LucideIcon } from 'lucide-react'

export type NavItem = {
  /** Đường dẫn con của /phu-huynh. */
  path: string
  /** Tên mục. Thanh menu chỉ có icon nên đây là tên đọc cho trình đọc màn hình và chữ hiện khi rê chuột. */
  label: string
  icon: LucideIcon
}

/** Thứ tự và tên đúng như menu trái trong bản thiết kế. "Thêm thiết bị" đi vào từ màn Trẻ em và thiết bị nên không có mục riêng. */
export const NAV_ITEMS: NavItem[] = [
  { path: 'tong-quan', label: 'Tổng quan', icon: LayoutDashboard },
  { path: 'tre-em', label: 'Trẻ em và thiết bị', icon: Users },
  { path: 'yeu-cau', label: 'Yêu cầu', icon: Inbox },
  { path: 'quota-lich', label: 'Quota và lịch tuần', icon: CalendarDays },
  { path: 'ung-dung', label: 'Ứng dụng và tên miền', icon: LayoutGrid },
  { path: 'bao-cao', label: 'Báo cáo', icon: ChartColumn },
  { path: 'nhat-ky', label: 'Nhật ký truy cập', icon: ScrollText },
  { path: 'chinh-sach', label: 'Cài đặt và đồng thuận', icon: ShieldCheck },
  { path: 'tai-khoan', label: 'Tài khoản và bảo mật', icon: KeyRound },
]
