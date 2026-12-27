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
  // tạm nghỉ của phụ huynh 2 giờ (điểm cộng của đề F4), và kết thúc sớm
  | { type: 'pauseDevice'; deviceId: string }
  | { type: 'resumeDevice'; deviceId: string }
  // nhiệm vụ có thưởng giờ (điểm cộng của đề F1)
  | { type: 'assignMission'; childId: string; title: string; minutes: number }
  | { type: 'approveMission'; missionId: string }
  | { type: 'returnMission'; missionId: string }
  | { type: 'cancelMission'; missionId: string }
  | { type: 'missionDone'; missionId: string }
  // máy của trẻ
  | { type: 'uninstallApp'; deviceId: string }
  | { type: 'uninstallByParent'; deviceId: string }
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
  /** Phụ huynh tải báo cáo về máy (đề F3.6): ghi nhật ký để trẻ biết dữ liệu của mình đã được lưu ra ngoài ứng dụng. */
  | { type: 'exportReport'; childId: string; range: 7 | 30; format: 'csv' | 'pdf' }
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
