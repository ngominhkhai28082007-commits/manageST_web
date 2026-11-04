import { Clock } from 'lucide-react'
import { useEffect, useState } from 'react'
import type { ReactNode } from 'react'
import { Navigate } from 'react-router-dom'
import { useStore } from '../data/useStore.ts'

type Props = {
  title: string
  subtitle?: ReactNode
  children: ReactNode
}

/** Khung chung của các màn tài khoản: nền nhạt có vài hình tròn trang trí, thẻ trắng ở giữa. */
export function AuthLayout({ title, subtitle, children }: Props) {
  useEffect(() => {
    document.title = `${title} · Giờ Xanh`
  }, [title])

  return (
    <div className="relative flex min-h-screen flex-col overflow-hidden bg-auth">
      <i aria-hidden className="pointer-events-none absolute -bottom-40 -left-28 size-[420px] rounded-full bg-blue-soft" />
      <i aria-hidden className="pointer-events-none absolute -top-28 -right-20 size-[300px] rounded-full bg-accent-soft" />
      <i aria-hidden className="pointer-events-none absolute right-24 bottom-16 size-40 rounded-full bg-yellow-soft" />
      <i aria-hidden className="pointer-events-none absolute top-32 left-36 size-24 rounded-full bg-pink-soft" />

      <header className="relative z-10 flex items-center justify-between gap-3 px-10 py-7">
        <div className="flex items-center gap-2.5 text-base font-bold">
          <span className="grid size-9 place-items-center rounded-control bg-primary text-white">
            <Clock className="size-5" aria-hidden />
          </span>
          Giờ Xanh
        </div>
        <span className="text-[13px] text-muted">Tài khoản phụ huynh</span>
      </header>

      <main className="relative z-10 grid flex-1 place-items-center px-6 pb-14">
        <section className="flex w-full max-w-[480px] flex-col gap-4 rounded-dialog border border-line bg-surface p-8 shadow-[0_8px_24px_rgb(14_36_51/0.08)]">
          <div>
            <h1 className="text-[28px] leading-tight font-bold tracking-tight">{title}</h1>
            {subtitle && <p className="mt-2 text-sm text-muted">{subtitle}</p>}
          </div>
          {children}
        </section>
      </main>
    </div>
  )
}

/**
 * Đã đăng nhập sẵn lúc mở màn này thì chuyển thẳng vào Tổng quan. Chỉ xét một lần lúc mới mở:
 * nếu xét liên tục, vừa đăng ký xong (có phiên) sẽ bị đá sang Tổng quan thay vì sang bước Thêm thiết bị.
 */
export function SkipIfLoggedIn(): ReactNode {
  const { state } = useStore()
  const [wasLoggedIn] = useState(() => state.accounts.some((a) => a.username === state.sessionUser))
  return wasLoggedIn ? <Navigate to="/phu-huynh/tong-quan" replace /> : null
}
