import { REPORT_GROUPS } from '../../data/types.ts'
import type { ReportGroup } from '../../data/types.ts'

/** Màu cố định của từng nhóm ứng dụng: giống nhau ở mọi biểu đồ để phụ huynh và trẻ đọc cùng một cách. */
export const GROUP_STYLE: Record<ReportGroup, { fill: string; swatch: string }> = {
  'Trò chơi': { fill: 'fill-cat-game', swatch: 'bg-cat-game' },
  'Học tập': { fill: 'fill-cat-study', swatch: 'bg-cat-study' },
  'Giải trí': { fill: 'fill-cat-fun', swatch: 'bg-cat-fun' },
  Khác: { fill: 'fill-cat-other', swatch: 'bg-cat-other' },
}

export type StackedDay = { label: string; byGroup: Record<ReportGroup, number>; quota: number }

export const totalOf = (d: StackedDay): number => REPORT_GROUPS.reduce((sum, g) => sum + d.byGroup[g], 0)
