import { Hourglass } from 'lucide-react'
import { Card } from '../../components/ui/Card.tsx'
import { EmptyState } from '../../components/ui/EmptyState.tsx'
import { Topbar } from '../Topbar.tsx'

/** Chỗ giữ cho các màn chưa làm, để menu bấm vào đâu cũng có khung và có lời giải thích. Mỗi bước sau thay dần bằng màn thật. */
export default function Placeholder({ title }: { title: string }) {
  return (
    <>
      <Topbar title={title} />
      <Card>
        <EmptyState icon={Hourglass} title="Màn này sẽ có ở bước sau">
          Khung, menu và dữ liệu mẫu đã sẵn sàng. Nội dung màn “{title}” được làm trong các bước tiếp theo.
        </EmptyState>
      </Card>
    </>
  )
}
