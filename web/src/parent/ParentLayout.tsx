import { Navigate, Outlet, useLocation } from 'react-router-dom'
import { useStore } from '../data/useStore.ts'
import { MobileNav, Sidebar } from './Sidebar.tsx'

/** Khung chung của mọi màn phụ huynh: menu trái đứng yên (điện thoại: thanh trên cùng có nút mở menu), nội dung đổi theo địa chỉ. */
export default function ParentLayout() {
  const { state } = useStore()
  const location = useLocation()

  // Chưa đăng nhập (hoặc tài khoản đã bị xóa) thì sang màn Đăng nhập, nhớ trang đang định vào để quay lại sau.
  if (!state.accounts.some((a) => a.username === state.sessionUser)) {
    return <Navigate to="/dang-nhap" replace state={{ from: location.pathname + location.search }} />
  }

  return (
    <div className="flex min-h-screen flex-col md:flex-row">
      <a
        href="#noi-dung"
        className="sr-only focus:not-sr-only focus:fixed focus:top-3 focus:left-3 focus:z-50 focus:rounded-control focus:bg-primary focus:px-4 focus:py-2 focus:font-semibold focus:text-white"
      >
        Bỏ qua menu
      </a>
      <Sidebar />
      <MobileNav />
      <main id="noi-dung" tabIndex={-1} className="flex min-w-0 flex-1 flex-col gap-4 px-4 pt-4 pb-8 outline-none md:px-7 md:pt-6">
        <Outlet />
      </main>
    </div>
  )
}
