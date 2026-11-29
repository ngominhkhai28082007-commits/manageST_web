import { Check, Eye, Trash2 } from 'lucide-react'
import { Button } from '../../components/ui/Button.tsx'
import { Dialog } from '../../components/ui/Dialog.tsx'

type Props = {
  childName: string
  onConfirm: () => void
  onClose: () => void
}

/**
 * Xác nhận xóa toàn bộ dữ liệu của một trẻ. Nói rõ ba điều trước khi bấm: cái gì mất, cái gì còn,
 * và trẻ sẽ thấy việc xóa này (Quy định 4: không có hành động nào với dữ liệu của trẻ mà trẻ không biết).
 */
export function DeleteDataDialog({ childName, onConfirm, onClose }: Props) {
  return (
    <Dialog
      open
      onClose={onClose}
      title={`Xóa toàn bộ dữ liệu của ${childName}?`}
      footer={
        <>
          <Button onClick={onClose}>Hủy</Button>
          <Button variant="danger" icon={Trash2} onClick={onConfirm}>
            Xóa toàn bộ dữ liệu
          </Button>
        </>
      }
    >
      <p>
        Thời gian dùng máy, báo cáo, các yêu cầu, nhiệm vụ và giờ thưởng hôm nay của {childName} sẽ bị xóa trên máy chủ và trên máy của trẻ. Không thể khôi phục.
      </p>
      <div className="mt-3 flex flex-col gap-2.5 rounded-xl bg-gray-soft px-4 py-3.5 text-[13px] leading-relaxed text-muted">
        <div className="flex items-start gap-2.5">
          <span className="grid size-[22px] shrink-0 place-items-center rounded-full bg-accent text-white">
            <Check className="size-3" strokeWidth={3.4} aria-hidden />
          </span>
          Vẫn được giữ: quota, lịch tuần, danh sách ứng dụng và tên miền, nhật ký truy cập.
        </div>
        <div className="flex items-start gap-2.5">
          <span className="grid size-[22px] shrink-0 place-items-center rounded-full bg-blue-soft text-blue-ink">
            <Eye className="size-[13px]" aria-hidden />
          </span>
          {childName} sẽ thấy việc xóa này trong nhật ký và Màn hình minh bạch.
        </div>
      </div>
    </Dialog>
  )
}
