import { TransparencyView } from '../../child/windows/TransparencyView.tsx'

/**
 * Bản xem trước "trẻ nhìn thấy gì" ngay trong dashboard phụ huynh (nút "Xem như trẻ").
 * Dùng đúng TransparencyView của máy trẻ nên hai bên không thể lệch nhau (Quy định 4).
 */
export function TransparencyPreview({ childId }: { childId: string }) {
  return (
    <div className="-mx-1 rounded-card bg-canvas p-5">
      <TransparencyView childId={childId} />
    </div>
  )
}
