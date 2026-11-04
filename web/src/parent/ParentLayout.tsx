import { Outlet } from 'react-router-dom'
import { Sidebar } from './Sidebar.tsx'

/** Khung chung của mọi màn phụ huynh: menu trái đứng yên, nội dung đổi theo địa chỉ. */
export default function ParentLayout() {
  return (
    <div className="flex min-h-screen">
      <a
        href="#noi-dung"
        className="sr-only focus:not-sr-only focus:fixed focus:top-3 focus:left-3 focus:z-50 focus:rounded-control focus:bg-primary focus:px-4 focus:py-2 focus:font-semibold focus:text-white"
      >
        Bỏ qua menu
      </a>
      <Sidebar />
      <main id="noi-dung" tabIndex={-1} className="flex min-w-0 flex-1 flex-col gap-4 px-7 pt-6 pb-8 outline-none">
        <Outlet />
      </main>
    </div>
  )
}
