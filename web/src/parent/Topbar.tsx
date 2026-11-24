import { Bell } from 'lucide-react'
import { useEffect } from 'react'
import type { ReactNode } from 'react'
import { Link } from 'react-router-dom'
import { Avatar } from '../components/ui/Avatar.tsx'
import { pendingRequests } from '../data/selectors.ts'
import { useSelector } from '../data/useStore.ts'
import { ChildPicker } from './ChildPicker.tsx'

type Props = {
  title: string
  /** Nút riêng của màn này (ví dụ "Xem như trẻ"), đứng bên trái phần công cụ chung. */
  actions?: ReactNode
}

/** Thanh trên cùng: tên màn bên trái; công cụ riêng của màn, chọn trẻ, chuông và tài khoản bên phải. */
export function Topbar({ title, actions }: Props) {
  const pending = useSelector((s) => pendingRequests(s).length)
  const accountName = useSelector((s) => s.accounts.find((a) => a.username === s.sessionUser)?.displayName)

  useEffect(() => {
    document.title = `${title} · Giờ Xanh`
  }, [title])

  return (
    <header className="flex min-h-12 flex-wrap items-center justify-between gap-3">
      <h1 className="text-[26px] font-bold tracking-tight">{title}</h1>
      <div className="flex flex-wrap items-center gap-2.5 print:hidden">
        {actions}
        <ChildPicker />
        <Link
          to="/phu-huynh/yeu-cau"
          aria-label={pending > 0 ? `Thông báo: ${pending} yêu cầu đang chờ` : 'Thông báo: không có yêu cầu mới'}
          className="relative grid size-11 place-items-center rounded-xl border border-line bg-surface text-muted transition-[background-color,border-color,transform] duration-150 ease-out-strong hover:border-primary hover:bg-primary-soft active:scale-95"
        >
          <Bell className="size-[18px]" aria-hidden />
          {pending > 0 && (
            <span aria-hidden className="absolute top-2.5 right-2.5 size-[9px] rounded-full border-2 border-surface bg-danger-solid box-content" />
          )}
        </Link>
        <Avatar name={accountName ?? 'Phụ huynh'} tone="blue" />
      </div>
    </header>
  )
}
