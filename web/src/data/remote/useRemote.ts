import { createContext, useContext } from 'react'
import type { DeviceCreds } from '../../api/session.ts'

/** Những việc chỉ có khi web nói chuyện với máy chủ thật (không có ở bản "máy chủ giả"). */
export type Remote = {
  kind: 'parent' | 'device'
  /** Phụ huynh: nhận token sau khi đăng nhập, và chỉ trả về khi dữ liệu đã tải xong (để màn sau không bật ngược ra Đăng nhập). */
  /** Máy chủ vừa đặt cookie phiên (đăng nhập, đăng ký, Google): đọc trạng thái bằng cookie đó. */
  signIn: () => Promise<void>
  signOut: () => void
  /** Máy trẻ: lưu token thiết bị vừa nhận được sau khi trẻ đồng ý, rồi tải dữ liệu. */
  pair: (creds: DeviceCreds) => Promise<void>
  /** Máy trẻ: quên máy này (sau khi gỡ app hoặc thu hồi) để ghép nối lại từ đầu. */
  forgetDevice: () => void
  /** Máy trẻ: phụ huynh gõ mật khẩu ngay trên máy để gỡ app. Sai thì ném ApiError, không có gì bị gỡ. */
  uninstallByParent: (password: string, totpCode?: string) => Promise<void>
  /** Máy trẻ đã có token thiết bị chưa. */
  paired: boolean
  /** Công cụ demo: cho agent trên tab này ngừng gửi heartbeat, như thể máy mất mạng. */
  agentOnline: boolean
}

export const RemoteContext = createContext<Remote | null>(null)

/** Trả null khi đang chạy bản "máy chủ giả" (không có VITE_API_URL). */
export function useRemote(): Remote | null {
  return useContext(RemoteContext)
}
