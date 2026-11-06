import { Clock, LogOut } from 'lucide-react'
import type { ReactNode } from 'react'
import { NavLink, useNavigate } from 'react-router-dom'
import { pendingRequests } from '../data/selectors.ts'
import { useSelector, useStore } from '../data/useStore.ts'
import { cn } from '../lib/cn.ts'
import { NAV_ITEMS } from './nav.ts'

/** Ô vuông chứa icon: cùng kích cỡ và cùng kiểu rê chuột cho mọi mục, kể cả nút Đăng xuất. */
const CELL = 'group/rail relative grid size-12 place-items-center rounded-xl transition-[background-color,color,transform] duration-150 ease-out-strong active:scale-[0.97]'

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
export function Sidebar() {
  const { dispatch } = useStore()
  const navigate = useNavigate()
  const pending = useSelector((s) => pendingRequests(s).length)

  const logout = () => {
    dispatch({ type: 'logout' })
    navigate('/dang-nhap')
  }

  return (
    <aside className="sticky top-3 z-20 my-3 ml-3 flex h-[calc(100vh-24px)] min-h-[560px] w-[72px] shrink-0 flex-col items-center gap-2 rounded-[20px] border border-line bg-surface px-2.5 py-3.5 shadow-[0_4px_16px_rgb(14_36_51/0.06)]">
      <div role="img" aria-label="Giờ Xanh" className="mb-3 grid size-10 place-items-center rounded-control bg-primary text-white">
        <Clock className="size-5" aria-hidden />
      </div>

      <nav aria-label="Menu chính" className="flex flex-1 flex-col items-center gap-2">
        {NAV_ITEMS.map((item) => (
          <NavLink
            key={item.path}
            to={`/phu-huynh/${item.path}`}
            aria-label={item.label}
            className={({ isActive }) => cn(CELL, isActive ? 'bg-primary text-white' : 'text-muted hover:bg-primary-soft hover:text-ink')}
          >
            <item.icon className="size-6" aria-hidden />
            {item.path === 'yeu-cau' && pending > 0 && (
              <span className="absolute top-0.5 right-0.5 grid h-[18px] min-w-[18px] place-items-center rounded-full bg-danger-solid px-1 text-[11px] font-bold text-white ring-2 ring-surface">
                {pending > 99 ? '99+' : pending}
                <span className="sr-only"> yêu cầu đang chờ</span>
              </span>
            )}
            <RailTip>{item.label}</RailTip>
          </NavLink>
        ))}
      </nav>

      <button type="button" aria-label="Đăng xuất" onClick={logout} className={cn(CELL, 'text-muted hover:bg-primary-soft hover:text-ink')}>
        <LogOut className="size-6" aria-hidden />
        <RailTip>Đăng xuất</RailTip>
      </button>
    </aside>
  )
}
