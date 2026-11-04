import { CircleQuestionMark, Gamepad2, GraduationCap, Globe, MessageCircle, Palette, Play } from 'lucide-react'
import type { LucideIcon } from 'lucide-react'
import type { AppGroup } from '../data/types.ts'
import type { ProgressTone } from '../components/ui/ProgressBar.tsx'

type GroupStyle = {
  icon: LucideIcon
  /** Màu ô icon (nền nhạt, icon đậm). */
  tile: string
  /** Màu thanh tỉ lệ, khớp với màu nhóm trên biểu đồ. */
  tone: ProgressTone
}

// Bảy nhóm ứng dụng: bốn nhóm có màu riêng như biểu đồ, ba nhóm còn lại dùng màu của "Khác".
const GROUP_STYLE: Record<AppGroup, GroupStyle> = {
  'Trò chơi': { icon: Gamepad2, tile: 'bg-orange-soft text-orange-ink', tone: 'game' },
  'Học tập': { icon: GraduationCap, tile: 'bg-blue-soft text-blue-ink', tone: 'study' },
  'Giải trí': { icon: Play, tile: 'bg-accent-soft text-accent', tone: 'fun' },
  'Công cụ': { icon: Globe, tile: 'bg-yellow-soft text-yellow-ink', tone: 'other' },
  'Liên lạc': { icon: MessageCircle, tile: 'bg-yellow-soft text-yellow-ink', tone: 'other' },
  'Sáng tạo': { icon: Palette, tile: 'bg-yellow-soft text-yellow-ink', tone: 'other' },
  'Chưa phân loại': { icon: CircleQuestionMark, tile: 'bg-gray-soft text-muted', tone: 'other' },
}

export function groupStyleOf(group: AppGroup | undefined): GroupStyle {
  return GROUP_STYLE[group ?? 'Chưa phân loại']
}
