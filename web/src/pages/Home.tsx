import { ArrowRight, Clock, Columns2, LayoutDashboard, MonitorSmartphone } from 'lucide-react'
import type { LucideIcon } from 'lucide-react'
import { Link } from 'react-router-dom'
import { IS_REMOTE } from '../api/config.ts'

type Entry = {
  to: string
  title: string
  text: string
  icon: LucideIcon
  tileClass: string
}

// Hai cổng vào của bản bấm thử: phụ huynh và máy của trẻ.
const entries: Entry[] = [
  {
    to: '/phu-huynh',
    title: 'Dashboard phụ huynh',
    text: 'Đặt quota, duyệt yêu cầu xin thêm giờ và đọc báo cáo.',
    icon: LayoutDashboard,
    tileClass: 'bg-blue-soft text-blue-ink',
  },
  {
    to: '/may-tre',
    title: 'Máy của trẻ',
    text: 'Đồng hồ ở khay hệ thống, xin thêm giờ và Màn hình minh bạch.',
    icon: MonitorSmartphone,
    tileClass: 'bg-accent-soft text-accent',
  },
]

export default function Home() {
  return (
    <div className="relative flex min-h-screen flex-col overflow-hidden">
      <i aria-hidden className="pointer-events-none absolute -bottom-40 -left-28 size-[420px] rounded-full bg-blue-soft" />
      <i aria-hidden className="pointer-events-none absolute -top-28 -right-20 size-[300px] rounded-full bg-accent-soft" />
      <i aria-hidden className="pointer-events-none absolute right-24 bottom-16 size-40 rounded-full bg-yellow-soft" />
      <i aria-hidden className="pointer-events-none absolute top-32 left-36 size-24 rounded-full bg-pink-soft" />

      <header className="relative z-10 flex items-center gap-3 px-10 py-7">
        <span className="grid size-9 place-items-center rounded-control bg-primary text-white">
          <Clock className="size-5" aria-hidden />
        </span>
        <span className="text-base font-bold">Giờ Xanh</span>
      </header>

      <main className="relative z-10 mx-auto flex w-full max-w-[880px] flex-1 flex-col justify-center gap-10 px-8 pb-24">
        <div className="flex flex-col gap-3">
          <span className="w-fit rounded-full bg-primary-soft px-3.5 py-1 text-[13px] font-semibold text-blue-ink">
            {IS_REMOTE ? 'Đang nối với máy chủ thật' : 'Bản bấm thử · dữ liệu mẫu'}
          </span>
          <h1 className="text-[40px] leading-[1.15] font-bold tracking-tight">Bạn muốn xem bên nào?</h1>
          <p className="max-w-xl text-lg text-muted">
            Cùng một kho dữ liệu cho cả hai bên. Phụ huynh bấm Duyệt thì đồng hồ của trẻ cộng giờ ngay.
          </p>
        </div>

        <div className="grid grid-cols-2 gap-5">
          {entries.map(({ to, title, text, icon: Icon, tileClass }) => (
            <Link
              key={to}
              to={to}
              className="group flex flex-col gap-4 rounded-card border border-line bg-surface p-7 transition-[transform,border-color] duration-200 ease-out-strong hover:-translate-y-1 hover:border-primary/40 active:scale-[0.98]"
            >
              <span className={`grid size-14 place-items-center rounded-2xl ${tileClass}`}>
                <Icon className="size-7" aria-hidden />
              </span>
              <span className="flex flex-col gap-1.5">
                <span className="text-xl font-bold">{title}</span>
                <span className="text-[15px] leading-relaxed text-muted">{text}</span>
              </span>
              <span className="mt-1 flex items-center gap-2 text-sm font-semibold text-primary">
                Vào xem
                <ArrowRight
                  className="size-4 transition-transform duration-200 ease-out-strong group-hover:translate-x-1"
                  aria-hidden
                />
              </span>
            </Link>
          ))}
        </div>

        <p className="flex items-center gap-2.5 text-sm text-muted">
          <Columns2 className="size-[18px] shrink-0 text-faint" aria-hidden />
          Mẹo: mở hai tab cạnh nhau để thấy hai bên đồng bộ với nhau.
        </p>
      </main>
    </div>
  )
}
