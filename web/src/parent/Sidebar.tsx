import { LogOut, Menu, X } from 'lucide-react'
import { useState } from 'react'
import type { ReactNode } from 'react'
import { NavLink, useNavigate } from 'react-router-dom'
import { Logo } from '../components/Logo.tsx'
import { useModalDialog } from '../components/ui/useModalDialog.ts'
import { pendingRequests } from '../data/selectors.ts'
import { useSelector, useStore } from '../data/useStore.ts'
import { cn } from '../lib/cn.ts'
import { NAV_ITEMS } from './nav.ts'

/** Ô vuông chứa icon: cùng kích cỡ và cùng kiểu rê chuột cho mọi mục, kể cả nút Đăng xuất. */
const CELL = 'group/rail relative grid size-11 place-items-center rounded-xl transition-[background-color,color,transform] duration-150 ease-out-strong active:scale-[0.97]'

/** Tên mục hiện ngay khi rê chuột hoặc Tab tới (không chờ như chú thích mặc định của trình duyệt). Tên đọc cho trình đọc màn hình nằm ở aria-label của ô. */
function RailTip({ children }: { children: ReactNode }) {
  return (
    <span
      aria-hidden
      className="pointer-events-none absolute top-1/2 left-[calc(100%+12px)] z-30 -translate-y-1/2 rounded-lg bg-ink px-2.5 py-1.5 text-xs font-semibold whitespace-nowrap text-white opacity-0 transition-opacity duration-150 ease-out group-hover/rail:opacity-100 group-focus-visible/rail:opacity-100"
    >
      {children}
    </span>
  )
}

/**
 * Menu trái dạng thanh icon dọc, không có chữ: logo ở trên, các mục ở giữa, Đăng xuất ở dưới.
 * Mục đang mở là ô xanh đặc. Số yêu cầu đang chờ là dấu đỏ nhỏ ở góc icon "Yêu cầu".
 */
function useLogout() {
  const { dispatch } = useStore()
  const navigate = useNavigate()
  return () => {
    dispatch({ type: 'logout' })
    navigate('/dang-nhap')
  }
}

function PendingBadge({ count, className }: { count: number; className?: string }) {
  if (count <= 0) return null
  return (
    <span className={cn('grid h-[18px] min-w-[18px] place-items-center rounded-full bg-danger-solid px-1 text-[11px] font-bold text-white', className)}>
      {count > 99 ? '99+' : count}
      <span className="sr-only"> yêu cầu đang chờ</span>
    </span>
  )
}

export function Sidebar() {
  const logout = useLogout()
  const pending = useSelector((s) => pendingRequests(s).length)

  return (
    <aside className="sticky top-3 z-20 my-3 ml-3 hidden h-[calc(100vh-24px)] min-h-[560px] w-[72px] shrink-0 flex-col md:flex print:hidden items-center gap-2 rounded-[20px] border border-line bg-surface px-2.5 py-3.5 shadow-[0_4px_16px_rgb(14_36_51/0.06)]">
      <Logo variant="tile" label="Giờ Xanh" className="mb-3 size-12" />

      <nav aria-label="Menu chính" className="flex flex-1 flex-col items-center gap-2">
        {NAV_ITEMS.map((item) => (
          <NavLink
            key={item.path}
            to={`/phu-huynh/${item.path}`}
            aria-label={item.label}
            className={({ isActive }) => cn(CELL, isActive ? 'bg-primary text-white' : 'text-muted hover:bg-primary-soft hover:text-ink')}
          >
            <item.icon className="size-7" aria-hidden />
            {item.path === 'yeu-cau' && <PendingBadge count={pending} className="absolute top-0.5 right-0.5 ring-2 ring-surface" />}
            <RailTip>{item.label}</RailTip>
          </NavLink>
        ))}
      </nav>

      <button type="button" aria-label="Đăng xuất" onClick={logout} className={cn(CELL, 'text-muted hover:bg-primary-soft hover:text-ink')}>
        <LogOut className="size-7" aria-hidden />
        <RailTip>Đăng xuất</RailTip>
      </button>
    </aside>
  )
}

/**
 * Điện thoại và máy tính bảng dọc (dưới 768 px): thanh trên cùng chỉ có logo và nút "Menu". Menu mở thành ngăn kéo từ mép trái,
 * có cả tên mục (màn nhỏ không có rê chuột để hiện tên). Dùng <dialog> gốc nên Esc, bấm nền tối và giữ focus bên trong đã có sẵn.
 */
export function MobileNav() {
  const [open, setOpen] = useState(false)
  const close = () => setOpen(false)
  const modal = useModalDialog(open, close)
  const logout = useLogout()
  const pending = useSelector((s) => pendingRequests(s).length)

  return (
    <div className="sticky top-0 z-20 flex h-14 items-center justify-between border-b border-line bg-surface px-4 md:hidden print:hidden">
      <div className="flex items-center gap-2.5">
        <Logo variant="tile" label="Giờ Xanh" className="size-9" />
        <span className="text-base font-bold">Giờ Xanh</span>
      </div>
      <button
        type="button"
        onClick={() => setOpen(true)}
        aria-haspopup="dialog"
        aria-expanded={open}
        className="relative flex h-11 items-center gap-2 rounded-xl border border-line px-3.5 font-semibold transition-transform duration-150 ease-out-strong active:scale-[0.97]"
      >
        <Menu className="size-5" aria-hidden />
        Menu
        <PendingBadge count={pending} className="absolute -top-1.5 -right-1.5 ring-2 ring-surface" />
      </button>

      <dialog
        {...modal}
        aria-label="Menu chính"
        className="m-0 h-dvh max-h-none w-[min(300px,85vw)] max-w-none bg-surface p-0 text-ink shadow-float backdrop:bg-ink/40 backdrop:animate-fade-in open:animate-drawer-in"
      >
        {open && (
          <div className="flex h-full flex-col gap-1 px-3 py-4">
            <div className="mb-3 flex items-center justify-between px-2">
              <span className="text-base font-bold">Menu</span>
              <button type="button" onClick={close} aria-label="Đóng menu" className="grid size-11 place-items-center rounded-xl text-muted hover:bg-primary-soft">
                <X className="size-5" aria-hidden />
              </button>
            </div>
            <nav aria-label="Menu chính" className="flex flex-1 flex-col gap-1">
              {NAV_ITEMS.map((item) => (
                <NavLink
                  key={item.path}
                  to={`/phu-huynh/${item.path}`}
                  onClick={close}
                  className={({ isActive }) =>
                    cn(
                      'flex h-12 items-center gap-3 rounded-xl px-3 font-semibold transition-colors duration-150',
                      isActive ? 'bg-primary text-white' : 'text-ink hover:bg-primary-soft',
                    )
                  }
                >
                  <item.icon className="size-5 shrink-0" aria-hidden />
                  <span className="flex-1">{item.label}</span>
                  {item.path === 'yeu-cau' && <PendingBadge count={pending} />}
                </NavLink>
              ))}
            </nav>
            <button type="button" onClick={logout} className="flex h-12 items-center gap-3 rounded-xl px-3 font-semibold text-muted hover:bg-primary-soft hover:text-ink">
              <LogOut className="size-5" aria-hidden />
              Đăng xuất
            </button>
          </div>
        )}
      </dialog>
    </div>
  )
}
