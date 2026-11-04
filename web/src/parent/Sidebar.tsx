import { Clock, LogOut } from 'lucide-react'
import { NavLink, useNavigate } from 'react-router-dom'
import { pendingRequests } from '../data/selectors.ts'
import { useSelector, useStore } from '../data/useStore.ts'
import { cn } from '../lib/cn.ts'
import { NAV_ITEMS } from './nav.ts'

export function Sidebar() {
  const { dispatch } = useStore()
  const navigate = useNavigate()
  const pending = useSelector((s) => pendingRequests(s).length)

  const logout = () => {
    dispatch({ type: 'logout' })
    // Màn đăng nhập làm ở Bước 7; từ giờ tới đó "Đăng xuất" đưa về trang chọn bên.
    navigate('/')
  }

  return (
    <aside className="sticky top-0 flex h-screen w-[232px] shrink-0 flex-col gap-1 overflow-y-auto border-r border-line bg-surface px-3.5 py-5">
      <div className="flex items-center gap-2.5 px-2 pb-[18px] text-base font-bold">
        <span className="grid size-9 place-items-center rounded-control bg-primary text-white">
          <Clock className="size-5" aria-hidden />
        </span>
        Giờ Xanh
      </div>

      <nav aria-label="Menu chính" className="flex flex-1 flex-col gap-1">
        {NAV_ITEMS.map((item) => (
          <NavLink
            key={item.path}
            to={`/phu-huynh/${item.path}`}
            className={({ isActive }) =>
              cn(
                'flex h-11 items-center gap-3 rounded-control pr-2.5 pl-1.5 transition-[background-color,color,transform] duration-150 ease-out-strong active:scale-[0.98]',
                isActive ? 'bg-primary font-semibold text-white' : 'font-medium text-muted hover:bg-primary-soft hover:text-ink',
              )
            }
          >
            {({ isActive }) => (
              <>
                <span
                  className={cn(
                    'grid size-8 shrink-0 place-items-center rounded-lg transition-colors duration-150',
                    isActive ? 'bg-white/20 text-white' : item.tile,
                  )}
                >
                  <item.icon className="size-[18px]" aria-hidden />
                </span>
                {item.label}
                {item.path === 'yeu-cau' && pending > 0 && (
                  <span
                    className={cn(
                      'ml-auto grid h-[22px] min-w-[22px] place-items-center rounded-full px-1.5 text-xs font-bold',
                      isActive ? 'bg-white text-primary' : 'bg-danger-solid text-white',
                    )}
                  >
                    {pending > 99 ? '99+' : pending}
                    <span className="sr-only"> yêu cầu đang chờ</span>
                  </span>
                )}
              </>
            )}
          </NavLink>
        ))}
      </nav>

      <button
        type="button"
        onClick={logout}
        className="flex h-11 items-center gap-3 rounded-control pr-2.5 pl-1.5 font-medium text-muted transition-[background-color,color,transform] duration-150 ease-out-strong hover:bg-primary-soft hover:text-ink active:scale-[0.98]"
      >
        <span className="grid size-8 shrink-0 place-items-center rounded-lg bg-gray-soft text-muted">
          <LogOut className="size-[18px]" aria-hidden />
        </span>
        Đăng xuất
      </button>
    </aside>
  )
}
