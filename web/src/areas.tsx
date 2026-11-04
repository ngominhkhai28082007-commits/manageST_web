import { Outlet } from 'react-router-dom'
import { IS_REMOTE } from './api/config.ts'
import { RemoteProvider } from './data/remote/RemoteProvider.tsx'

/**
 * Phụ huynh và máy trẻ là hai "người dùng" khác nhau của máy chủ, mỗi bên có chìa khóa riêng (token đăng nhập / token thiết bị),
 * nên mỗi bên có một kho dữ liệu riêng bao quanh các trang của mình. Bản "máy chủ giả" dùng một kho chung ở main.tsx.
 */
export function ParentArea() {
  return IS_REMOTE ? (
    <RemoteProvider kind="parent">
      <Outlet />
    </RemoteProvider>
  ) : (
    <Outlet />
  )
}

export function DeviceArea() {
  return IS_REMOTE ? (
    <RemoteProvider kind="device">
      <Outlet />
    </RemoteProvider>
  ) : (
    <Outlet />
  )
}
