import type { Device, Policy } from './types.ts'

// Mọi thay đổi dữ liệu đều đi qua một hành động có tên. Về sau mỗi hành động ứng với một lệnh gọi máy chủ.
export type Action =
  // chung
  | { type: 'reset' }
  | { type: 'selectChild'; childId: string }
  // yêu cầu của trẻ và quyết định của phụ huynh
  | { type: 'sendTimeRequest'; deviceId: string; minutes: number; reason: string; note?: string }
  | { type: 'sendAppRequest'; deviceId: string; appId: string; minutes: number; reason: string }
  | { type: 'sendSiteRequest'; deviceId: string; domain: string }
  | { type: 'cancelRequest'; requestId: string }
  | { type: 'approveRequest'; requestId: string; minutes: number; message?: string }
  | { type: 'rejectRequest'; requestId: string; message?: string }
  | { type: 'sendRevokeRequest'; deviceId: string; note?: string }
  | { type: 'confirmRevoke'; requestId: string }
  // phụ huynh chủ động thu hồi đồng thuận hoặc gỡ một thiết bị (không cần trẻ gửi yêu cầu)
  | { type: 'revokeDevice'; deviceId: string }
  | { type: 'unlinkDevice'; deviceId: string }
  // lệnh khẩn của phụ huynh: khóa máy ngay, mở khóa
  | { type: 'lockDevice'; deviceId: string }
  | { type: 'unlockDevice'; deviceId: string }
  // máy của trẻ
  | { type: 'uninstallApp'; deviceId: string }
  // chính sách
  | { type: 'addBonusTime'; childId: string; minutes: number }
  | { type: 'savePolicy'; childId: string; policy: Policy }
  // lệnh xuống máy trẻ
  | { type: 'advanceCommands' }
  | { type: 'cancelCommand'; commandId: string }
  | { type: 'retryCommand'; commandId: string }
  // thiết bị và dữ liệu
  | { type: 'setDeviceOnline'; deviceId: string; online: boolean }
  | { type: 'deleteChildData'; childId: string }
  | { type: 'removeDevice'; deviceId: string }
  | { type: 'updateChild'; childId: string; name: string; birthYear: number }
  | { type: 'logView'; childId: string; what: 'Báo cáo' | 'Nhật ký truy cập'; range?: 7 | 30 }
  // ghép nối thiết bị
  | {
      type: 'startPairing'
      childId?: string
      childName: string
      birthYear: number
      deviceName: string
      os: Device['os']
    }
  | { type: 'regeneratePairingCode'; deviceId?: string }
  | { type: 'enterPairingCode'; code: string }
  | { type: 'childConsent'; agree: boolean }
  | { type: 'cancelPairing' }
  // công cụ demo (không phải tính năng của sản phẩm)
  | { type: 'demoAddUsage'; deviceId: string; minutes: number }
  | { type: 'demoUseAllQuota'; deviceId: string }
  | { type: 'demoSetNow'; iso: string }
  // tài khoản
  | { type: 'register'; phone: string; username: string; password: string }
  | { type: 'login'; username: string }
  | { type: 'googleSignIn'; email: string; create: boolean }
  | { type: 'resetPassword'; username: string; password: string }
  | { type: 'logout' }
