import { Clock, Globe, LayoutGrid, ShieldCheck } from 'lucide-react'
import type { LucideIcon } from 'lucide-react'
import type { ChildRequest, RequestKind } from '../data/types.ts'
import { formatDuration } from '../lib/time.ts'

export const KIND_INFO: Record<RequestKind, { label: string; icon: LucideIcon; chip: string }> = {
  time: { label: 'Xin thêm giờ', icon: Clock, chip: 'bg-blue-soft text-blue-ink' },
  app: { label: 'Xin mở ứng dụng', icon: LayoutGrid, chip: 'bg-orange-soft text-orange-ink' },
  site: { label: 'Xin mở trang web', icon: Globe, chip: 'bg-yellow-soft text-yellow-ink' },
  revoke: { label: 'Thu hồi đồng thuận', icon: ShieldCheck, chip: 'bg-pink-soft text-pink-ink' },
}

/** Câu hỏi của trẻ, nói lại cho phụ huynh: "Bé An xin thêm 30 phút". */
export function describeAsk(r: ChildRequest, childName: string, appName: string): string {
  switch (r.kind) {
    case 'time':
      return `${childName} xin thêm ${formatDuration(r.minutes ?? 0)}`
    case 'app':
      return `${childName} xin mở ${appName} trong ${formatDuration(r.minutes ?? 0)}`
    case 'site':
      return `${childName} xin mở trang ${r.domain ?? ''}`
    case 'revoke':
      return `${childName} muốn thu hồi đồng thuận`
  }
}

/** Kết quả phụ huynh đã chọn, nói ngắn: "Duyệt 15 phút (Bé An xin 30 phút)", "Từ chối 30 phút". */
export function describeOutcome(r: ChildRequest, childName: string, appName: string): string {
  const asked = formatDuration(r.minutes ?? 0)
  switch (r.status) {
    case 'approved':
      if (r.kind === 'time') {
        const granted = r.grantedMinutes ?? r.minutes ?? 0
        return granted === r.minutes ? `Duyệt ${asked}` : `Duyệt ${formatDuration(granted)} (${childName} xin ${asked})`
      }
      return r.kind === 'app' ? `Duyệt mở ${appName} trong ${asked}` : `Duyệt mở trang ${r.domain ?? ''}`
    case 'rejected':
      return r.kind === 'time' ? `Từ chối ${asked}` : r.kind === 'app' ? `Từ chối mở ${appName}` : `Từ chối mở trang ${r.domain ?? ''}`
    case 'confirmed':
      return 'Đã xác nhận thu hồi đồng thuận'
    case 'cancelled':
      return `${childName} đã hủy yêu cầu này`
    case 'pending':
      return describeAsk(r, childName, appName)
  }
}
