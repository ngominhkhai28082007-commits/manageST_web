import type { DayKey } from '../lib/time.ts'

// ---- Trẻ, thiết bị -------------------------------------------------------

export type Child = {
  id: string
  name: string
  birthYear: number
}

/**
 * online / offline: app đang cài và đang ghi dữ liệu (máy có thể mất mạng).
 * uninstalled: trẻ đã gỡ app. revoked: đã thu hồi đồng thuận, app ngừng ghi.
 * pending: đã tạo, đang chờ ghép nối xong.
 */
export type DeviceStatus = 'online' | 'offline' | 'uninstalled' | 'revoked' | 'pending'

export type Device = {
  id: string
  childId: string
  name: string
  os: 'Windows 10' | 'Windows 11'
  status: DeviceStatus
  /** Lần cuối máy báo về. Chuỗi rỗng nếu chưa từng kết nối. */
  lastSeen: string
  consent: { parentAt?: string; childAt?: string }
  /** Phụ huynh đã bấm "Khóa ngay" và máy đã áp dụng. Hết khi máy áp dụng lệnh "Mở khóa". */
  parentLocked?: boolean
  /** "Tạm nghỉ của phụ huynh": tới lúc này máy không tính giới hạn thời gian. Đặt khi máy áp dụng lệnh "pause". */
  pausedUntil?: string
}

// ---- Chính sách của phụ huynh --------------------------------------------

export type AppGroup =
  | 'Trò chơi'
  | 'Công cụ'
  | 'Học tập'
  | 'Giải trí'
  | 'Liên lạc'
  | 'Sáng tạo'
  | 'Chưa phân loại'

/** Biểu đồ chỉ chia bốn nhóm cho dễ đọc; các nhóm còn lại gộp vào "Khác". */
export type ReportGroup = 'Trò chơi' | 'Học tập' | 'Giải trí' | 'Khác'

export const REPORT_GROUPS: readonly ReportGroup[] = ['Trò chơi', 'Học tập', 'Giải trí', 'Khác']

export function reportGroupOf(group: AppGroup): ReportGroup {
  if (group === 'Trò chơi' || group === 'Học tập' || group === 'Giải trí') return group
  return 'Khác'
}

export type Schedule = {
  id: string
  name: string
  /** lock: khóa máy. block-games: chặn các ứng dụng gắn với khung giờ này. */
  kind: 'lock' | 'block-games'
  /** "HH:MM". Nếu `to` nhỏ hơn hoặc bằng `from` thì khung giờ đi qua nửa đêm. */
  from: string
  to: string
  days: DayKey[]
}

export type AppEntry = {
  id: string
  name: string
  group: AppGroup
  rule: 'allow' | 'limit' | 'block'
  limitMinutes?: number
  /** Id khung giờ đang chặn ứng dụng này (ví dụ "Giờ học"). */
  blockedBy?: string
  /** Ứng dụng vừa được phát hiện, chưa phân loại. */
  isNew?: boolean
  /** SHA-256 các bản tệp chương trình đã gặp (đề F2.1). Máy chủ tự học từ máy trẻ; phụ huynh không sửa. */
  sha256?: string[]
}

/** 6 nhóm tên miền (đề F2.4), khóa giống cột `nhom` của bảng phân loại. */
export type DomainCategory = 'giao_duc' | 'giai_tri' | 'mang_xa_hoi' | 'tro_choi' | 'khong_phu_hop_lua_tuoi' | 'chua_phan_loai'
export type CategoryRule = 'allow' | 'block'

export type Policy = {
  quotaMode: 'same' | 'per-day'
  /** Quota mỗi ngày, tính bằng phút. */
  dailyQuota: Record<DayKey, number>
  /** Số phút phụ huynh cho thêm hôm nay (đã được máy trẻ áp dụng). */
  bonusToday: number
  reminderMinutes: number
  schedules: Schedule[]
  apps: AppEntry[]
  domainMode: 'blocklist' | 'allowlist'
  domains: string[]
  /** Nhóm nào cho phép, nhóm nào chặn. Chỉ áp dụng ở chế độ "chặn danh sách". */
  categoryRules: Record<DomainCategory, CategoryRule>
  /** Ngoại lệ: luôn cho phép dù nhóm của nó bị chặn (vd trang phụ huynh vừa duyệt cho mở). */
  allowDomains: string[]
  /** Chặn theo đường dẫn ở proxy HTTP cục bộ (đề F2, điểm cộng), dạng "tên-miền/đường-dẫn". Chỉ có tác dụng với trang http://. */
  blockedPaths?: string[]
  notifyNewApps: boolean
  /** Ngân sách riêng của từng nhóm ứng dụng mỗi ngày, phút (đề F1.6, vd trò chơi 45 phút). Bộ đếm độc lập với quota chung. */
  groupBudgets?: Partial<Record<AppGroup, number>>
  /** Nhóm không tính vào quota chung, vẫn dùng được khi đã hết giờ (vd học tập). Giờ khóa máy vẫn áp dụng. */
  quotaFreeGroups?: AppGroup[]
}

// ---- Dữ liệu sử dụng ------------------------------------------------------

export type UsageDay = {
  /** YYYY-MM-DD */
  date: string
  /** Số phút dùng theo từng ứng dụng (key là id ứng dụng). */
  byApp: Record<string, number>
  /** Số phút theo từng tên miền. Chỉ lưu tên miền, không lưu nội dung trang. */
  byDomain: Record<string, number>
  /** Số lần bị chặn trong ngày (mở ứng dụng bị chặn, máy bị khóa), đề F3.2. Không có nghĩa là 0. */
  blocked?: number
}

// ---- Yêu cầu của trẻ và lệnh xuống máy ------------------------------------

export type RequestKind = 'time' | 'app' | 'site' | 'revoke'
export type RequestStatus = 'pending' | 'approved' | 'rejected' | 'cancelled' | 'confirmed'

export type ChildRequest = {
  id: string
  childId: string
  deviceId: string
  kind: RequestKind
  createdAt: string
  minutes?: number
  appId?: string
  domain?: string
  reason?: string
  note?: string
  status: RequestStatus
  decidedAt?: string
  grantedMinutes?: number
  parentMessage?: string
  commandId?: string
}

export type CommandKind = 'grant-time' | 'open-app' | 'open-site' | 'delete-data' | 'policy' | 'revoke' | 'lock-now' | 'unlock' | 'pause' | 'resume'
export type CommandState = 'sent' | 'received' | 'applied' | 'failed' | 'cancelled'

/** Lệnh đi từ phụ huynh xuống máy của trẻ: Đã gửi, Máy trẻ đã nhận, Đã áp dụng. */
export type Command = {
  id: string
  deviceId: string
  kind: CommandKind
  state: CommandState
  createdAt: string
  appliedAt?: string
  requestId?: string
  minutes?: number
  appId?: string
  domain?: string
  /** Một lần cộng giờ gửi tới nhiều máy của trẻ có chung mã này: giờ thưởng chỉ cộng một lần (giống máy chủ). */
  grantId?: string
}

// ---- Nhật ký, ghép nối, tài khoản ----------------------------------------

export type AuditEntry = {
  id: string
  at: string
  actor: 'parent' | 'child' | 'system'
  childId?: string
  action: string
  detail: string
  /** IP của phụ huynh khi làm việc này. Chỉ máy chủ thật có, và chỉ gửi cho phụ huynh, không bao giờ gửi cho máy trẻ. */
  ip?: string
}

export type Pairing = {
  /** 8 ký tự chữ in hoa và số (`PAIRING_ALPHABET`), không có dấu cách. */
  code: string
  expiresAt: string
  childId: string
  deviceId: string
  state: 'waiting' | 'code-entered' | 'child-agreed' | 'child-declined'
  /** Lỗi khi trẻ nhập mã (sai mã, hết hạn). */
  error?: string
}

export type Account = {
  phone: string
  username: string
  password?: string
  googleEmail?: string
  displayName: string
}

export type Deletion = {
  childId: string
  startedAt: string
  serverDoneAt: string
  commandId?: string
}

/** Nhiệm vụ có thưởng giờ (đề F1, điểm cộng): phụ huynh giao, trẻ báo xong, phụ huynh duyệt thì cộng giờ. */
export type Mission = {
  id: string
  childId: string
  title: string
  /** Số phút thưởng khi được duyệt. */
  minutes: number
  status: 'open' | 'done' | 'approved' | 'cancelled'
  createdAt: string
  doneAt?: string
  decidedAt?: string
}

export type AppState = {
  version: 1
  /** Giờ giả lập hiện tại (không có Z). */
  now: string
  accounts: Account[]
  sessionUser?: string
  selectedChildId: string
  children: Child[]
  devices: Device[]
  policies: Record<string, Policy>
  /** Bảng phân loại tên miền -> nhóm. Máy chủ gửi bản đủ; bản bấm thử dùng một phần nhỏ. */
  domainCategories: Record<string, DomainCategory>
  usage: Record<string, UsageDay[]>
  requests: ChildRequest[]
  commands: Command[]
  audit: AuditEntry[]
  pairing?: Pairing
  deletions: Deletion[]
  /** Không có ở dữ liệu lưu từ trước khi có nhiệm vụ: coi như rỗng. */
  missions?: Mission[]
}
