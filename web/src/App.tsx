import { createBrowserRouter, createRoutesFromElements, Navigate, Route, RouterProvider } from 'react-router-dom'
import { IS_REMOTE } from './api/config.ts'
import { DeviceArea, ParentArea } from './areas.tsx'
import ForgotPassword from './auth/pages/ForgotPassword.tsx'
import Login from './auth/pages/Login.tsx'
import Register from './auth/pages/Register.tsx'
import ResetPassword from './auth/pages/ResetPassword.tsx'
import VerifyCode from './auth/pages/VerifyCode.tsx'
import ChildDesktop from './child/ChildDesktop.tsx'
import PairingFlow from './child/PairingFlow.tsx'
import RemotePairingFlow from './child/RemotePairingFlow.tsx'
import Home from './pages/Home.tsx'
import Landing from './pages/Landing.tsx'
import NotFound from './pages/NotFound.tsx'
import PublicPolicy from './pages/PublicPolicy.tsx'
import ParentLayout from './parent/ParentLayout.tsx'
import AddDevice from './parent/pages/AddDevice.tsx'
import AppsDomains from './parent/pages/AppsDomains.tsx'
import AuditLog from './parent/pages/AuditLog.tsx'
import ChildrenDevices from './parent/pages/ChildrenDevices.tsx'
import Overview from './parent/pages/Overview.tsx'
import ParentNotFound from './parent/pages/ParentNotFound.tsx'
import Policy from './parent/pages/Policy.tsx'
import Account from './parent/pages/Account.tsx'
import QuotaSchedule from './parent/pages/QuotaSchedule.tsx'
import Reports from './parent/pages/Reports.tsx'
import Requests from './parent/pages/Requests.tsx'

// Dùng bộ định tuyến "dữ liệu" (createBrowserRouter) thay vì <BrowserRouter> vì chỉ loại này mới chặn được việc rời trang
// khi còn thay đổi chưa lưu (useBlocker ở màn Quota và lịch tuần, Ứng dụng và tên miền).
const router = createBrowserRouter(
  createRoutesFromElements(
    <>
      <Route path="/" element={<Landing />} />
      <Route path="/vao" element={<Home />} />
      <Route path="/chinh-sach" element={<PublicPolicy />} />
      <Route element={<ParentArea />}>
      <Route path="/dang-nhap" element={<Login />} />
      <Route path="/dang-ky" element={<Register />} />
      <Route path="/quen-mat-khau" element={<ForgotPassword />} />
      <Route path="/quen-mat-khau/ma" element={<VerifyCode />} />
      <Route path="/quen-mat-khau/dat-lai" element={<ResetPassword />} />
      <Route path="/phu-huynh" element={<ParentLayout />}>
        <Route index element={<Navigate to="tong-quan" replace />} />
        <Route path="tong-quan" element={<Overview />} />
        <Route path="tre-em" element={<ChildrenDevices />} />
        <Route path="them-thiet-bi" element={<AddDevice />} />
        <Route path="yeu-cau" element={<Requests />} />
        <Route path="quota-lich" element={<QuotaSchedule />} />
        <Route path="ung-dung" element={<AppsDomains />} />
        <Route path="bao-cao" element={<Reports />} />
        <Route path="nhat-ky" element={<AuditLog />} />
        <Route path="chinh-sach" element={<Policy />} />
        <Route path="tai-khoan" element={<Account />} />
        <Route path="*" element={<ParentNotFound />} />
      </Route>
      </Route>
      <Route element={<DeviceArea />}>
        <Route path="/may-tre" element={<ChildDesktop />} />
        <Route path="/may-tre/ghep-noi" element={IS_REMOTE ? <RemotePairingFlow /> : <PairingFlow />} />
      </Route>
      <Route path="*" element={<NotFound />} />
    </>,
  ),
)

export default function App() {
  return <RouterProvider router={router} />
}
