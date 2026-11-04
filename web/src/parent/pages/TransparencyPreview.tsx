import { Eye } from 'lucide-react'

/**
 * Bản xem trước "trẻ nhìn thấy gì". Quy định 4: trẻ phải thấy đúng dữ liệu phụ huynh thấy.
 * Màn hình minh bạch thật (cùng gọi getChildDashboard) làm ở Bước 3; khi đó phần thân này sẽ được thay bằng chính màn đó.
 */
export function TransparencyPreview({ childName }: { childName: string }) {
  return (
    <div className="flex items-start gap-3 rounded-card bg-primary-soft p-4 text-blue-ink">
      <Eye className="mt-0.5 size-5 shrink-0" aria-hidden />
      <p>
        Ở đây sẽ hiện đúng màn hình mà {childName} thấy trên máy của mình: thời gian đã dùng, ứng dụng dùng nhiều nhất và
        những lần bố mẹ xem dữ liệu. Màn này được làm ở Bước 3, cùng với máy của trẻ.
      </p>
    </div>
  )
}
