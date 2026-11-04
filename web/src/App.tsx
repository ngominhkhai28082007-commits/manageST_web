import { BrowserRouter, Navigate, Route, Routes } from 'react-router-dom'
import Home from './pages/Home.tsx'
import NotFound from './pages/NotFound.tsx'
import { NAV_ITEMS } from './parent/nav.ts'
import ParentLayout from './parent/ParentLayout.tsx'
import Overview from './parent/pages/Overview.tsx'
import ParentNotFound from './parent/pages/ParentNotFound.tsx'
import Placeholder from './parent/pages/Placeholder.tsx'

export default function App() {
  return (
    <BrowserRouter>
      <Routes>
        <Route path="/" element={<Home />} />
        <Route path="/phu-huynh" element={<ParentLayout />}>
          <Route index element={<Navigate to="tong-quan" replace />} />
          <Route path="tong-quan" element={<Overview />} />
          {/* Các màn chưa làm: giữ khung và menu, thay dần bằng màn thật ở các bước sau. */}
          {NAV_ITEMS.filter((item) => item.path !== 'tong-quan').map((item) => (
            <Route key={item.path} path={item.path} element={<Placeholder title={item.label} />} />
          ))}
          <Route path="them-thiet-bi" element={<Placeholder title="Thêm thiết bị" />} />
          <Route path="*" element={<ParentNotFound />} />
        </Route>
        <Route path="*" element={<NotFound />} />
      </Routes>
    </BrowserRouter>
  )
}
