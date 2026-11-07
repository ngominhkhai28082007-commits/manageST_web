import { Compass } from 'lucide-react'
import { Link } from 'react-router-dom'
import { Card } from '../../components/ui/Card.tsx'
import { EmptyState } from '../../components/ui/EmptyState.tsx'
import { Topbar } from '../Topbar.tsx'

/** Gõ sai địa chỉ trong khu phụ huynh: vẫn giữ menu để bấm sang màn khác ngay, không phải quay về trang đầu. */
export default function ParentNotFound() {
  return (
    <>
      <Topbar title="Không tìm thấy trang" />
      <Card>
        <EmptyState
          icon={Compass}
          title="Chưa có trang này"
          action={
            <Link
              to="/phu-huynh/tong-quan"
              className="inline-flex h-11 items-center rounded-control bg-primary px-[18px] text-sm font-semibold text-white transition-[background-color,transform] duration-150 ease-out-strong hover:bg-primary-hover active:scale-[0.97]"
            >
              Về Tổng quan
            </Link>
          }
        >
          Đường dẫn có thể bị gõ sai. Bạn có thể chọn một mục trong menu bên trái.
        </EmptyState>
      </Card>
    </>
  )
}
