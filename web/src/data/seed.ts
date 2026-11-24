import { addMinutes, dateOf, dayKeyOf, shiftDays } from '../lib/time.ts'
import { DEFAULT_CATEGORY_RULES, DEMO_DOMAIN_CATEGORIES } from './categories.ts'
import type {
  AppEntry,
  AppState,
  AuditEntry,
  ChildRequest,
  Command,
  Device,
  Policy,
  Schedule,
  UsageDay,
} from './types.ts'

/** Mốc "bây giờ" cố định của bản bấm thử: Thứ Năm 22/10/2026, 20:30. Nhờ vậy lần trình bày nào cũng giống nhau. */
export const SEED_NOW = '2026-10-22T20:30:00'

const ago = (min: number): string => addMinutes(SEED_NOW, -min)

/** Chia `total` thành các phần nguyên theo tỉ lệ `weights`, tổng các phần luôn đúng bằng `total`. */
function split(total: number, weights: number[]): number[] {
  const sum = weights.reduce((a, b) => a + b, 0)
  const raw = weights.map((w) => (total * w) / sum)
  const parts = raw.map(Math.floor)
  let left = total - parts.reduce((a, b) => a + b, 0)
  const byFraction = raw.map((r, i) => ({ i, frac: r - Math.floor(r) })).sort((a, b) => b.frac - a.frac)
  for (let k = 0; left > 0; k = (k + 1) % byFraction.length) {
    parts[byFraction[k]!.i]! += 1
    left -= 1
  }
  return parts
}

// ---- Chính sách -----------------------------------------------------------

const SCHEDULES: Schedule[] = [
  { id: 'sch-sleep-weekday', name: 'Giờ ngủ ngày thường', kind: 'lock', from: '21:00', to: '07:00', days: ['T2', 'T3', 'T4', 'T5', 'CN'] },
  { id: 'sch-sleep-weekend', name: 'Giờ ngủ cuối tuần', kind: 'lock', from: '22:00', to: '08:00', days: ['T6', 'T7'] },
  { id: 'sch-study', name: 'Giờ học', kind: 'block-games', from: '19:00', to: '21:00', days: ['T2', 'T3', 'T4', 'T5', 'T6'] },
]

const APPS: AppEntry[] = [
  { id: 'app-game-a', name: 'Trò chơi A', group: 'Trò chơi', rule: 'limit', limitMinutes: 60, blockedBy: 'sch-study' },
  { id: 'app-game-b', name: 'Trò chơi B', group: 'Trò chơi', rule: 'block' },
  { id: 'app-browser', name: 'Trình duyệt', group: 'Công cụ', rule: 'allow' },
  { id: 'app-online-learning', name: 'Học trực tuyến', group: 'Học tập', rule: 'allow' },
  { id: 'app-video', name: 'Trình phát video', group: 'Giải trí', rule: 'limit', limitMinutes: 30, blockedBy: 'sch-study' },
  { id: 'app-chat', name: 'Ứng dụng nhắn tin', group: 'Liên lạc', rule: 'allow' },
  { id: 'app-draw', name: 'Vẽ tranh', group: 'Sáng tạo', rule: 'allow' },
  { id: 'app-game-c', name: 'Trò chơi C', group: 'Trò chơi', rule: 'limit', limitMinutes: 45, blockedBy: 'sch-study' },
  { id: 'app-new', name: 'Ứng dụng mới cài', group: 'Chưa phân loại', rule: 'allow', isNew: true },
]

const BLOCKED_DOMAINS = [
  'game-online.example',
  'mangxahoi.example',
  'video-ngan.example',
  'truyen-tranh.example',
  'cuoc-choi.example',
  'quangcao.example',
]

/** Chính sách mặc định cho trẻ mới thêm: quota 2 giờ mỗi ngày, chưa có ứng dụng nào được phân loại. */
export function createDefaultPolicy(): Policy {
  return {
    quotaMode: 'same',
    dailyQuota: { T2: 120, T3: 120, T4: 120, T5: 120, T6: 120, T7: 120, CN: 120 },
    bonusToday: 0,
    reminderMinutes: 10,
    schedules: [],
    apps: [],
    domainMode: 'blocklist',
    domains: [],
    categoryRules: { ...DEFAULT_CATEGORY_RULES },
    allowDomains: [],
    notifyNewApps: true,
  }
}

function createPolicyAn(): Policy {
  return {
    quotaMode: 'per-day',
    dailyQuota: { T2: 240, T3: 240, T4: 240, T5: 240, T6: 240, T7: 300, CN: 300 },
    bonusToday: 0,
    reminderMinutes: 10,
    schedules: structuredClone(SCHEDULES),
    apps: structuredClone(APPS),
    domainMode: 'blocklist',
    domains: [...BLOCKED_DOMAINS],
    categoryRules: { ...DEFAULT_CATEGORY_RULES },
    allowDomains: [],
    notifyNewApps: true,
  }
}

// ---- Dữ liệu sử dụng: 30 ngày, ngày cuối là hôm nay ------------------------

const D = {
  hoc: 'hoctructuyen.example',
  tin: 'tintuc.example',
  video: 'video.example',
  tra: 'tracuu.example',
  bando: 'bando.example',
}

type Groups = { g: number; s: number; e: number; o: number }

/** Từ số phút theo nhóm suy ra số phút theo từng ứng dụng (tổng luôn khớp). */
function appsFromGroups({ g, s, e, o }: Groups): Record<string, number> {
  const [gameA, gameC] = split(g, [4, 1]) as [number, number]
  const [browser, chat, draw] = split(o, [6, 2.5, 1.5]) as [number, number, number]
  return {
    'app-game-a': gameA,
    'app-game-c': gameC,
    'app-online-learning': s,
    'app-video': e,
    'app-browser': browser,
    'app-chat': chat,
    'app-draw': draw,
  }
}

// Sáu ngày gần nhất (T6, T7, CN, T2, T3, T4) lấy đúng số liệu trong wireframe báo cáo.
const RECENT: { groups: Groups; domains: number[] }[] = [
  { groups: { g: 75, s: 51, e: 42, o: 42 }, domains: [18, 9, 9, 5, 4] },
  { groups: { g: 93, s: 69, e: 54, o: 54 }, domains: [20, 10, 10, 6, 5] },
  { groups: { g: 84, s: 60, e: 48, o: 48 }, domains: [17, 8, 8, 4, 3] },
  { groups: { g: 51, s: 39, e: 30, o: 30 }, domains: [12, 6, 6, 3, 2] },
  { groups: { g: 63, s: 45, e: 36, o: 36 }, domains: [13, 7, 6, 3, 3] },
  { groups: { g: 77, s: 64, e: 52, o: 32 }, domains: [15, 7, 7, 4, 3] },
]

const DOMAIN_ORDER = [D.hoc, D.tin, D.video, D.tra, D.bando]

function domainsOf(values: number[]): Record<string, number> {
  const out: Record<string, number> = {}
  DOMAIN_ORDER.forEach((d, i) => {
    const v = values[i] ?? 0
    if (v > 0) out[d] = v
  })
  return out
}

const FACTORS = [0.62, 0.85, 0.7, 0.55, 0.8, 0.9, 0.75, 0.66]

/** Số lần bị chặn 6 ngày trước hôm nay (cũ nhất trước), để màn Báo cáo có số liệu mẫu. */
const RECENT_BLOCKED = [1, 0, 3, 1, 0, 2]

function createUsageAn(): UsageDay[] {
  const today = dateOf(SEED_NOW)
  const days: UsageDay[] = []
  for (let back = 29; back >= 0; back -= 1) {
    const date = shiftDays(today, -back)
    if (back === 0) {
      days.push({
        date,
        byApp: { 'app-game-a': 50, 'app-browser': 40, 'app-online-learning': 25, 'app-video': 20 },
        byDomain: { [D.hoc]: 35, [D.tin]: 18, [D.video]: 12, [D.tra]: 6 },
        blocked: 2,
      })
    } else if (back <= 6) {
      const recent = RECENT[6 - back]!
      days.push({ date, byApp: appsFromGroups(recent.groups), byDomain: domainsOf(recent.domains), blocked: RECENT_BLOCKED[6 - back] })
    } else {
      const quota = ['T7', 'CN'].includes(dayKeyOf(`${date}T00:00:00`)) ? 300 : 240
      const total = Math.round((quota * FACTORS[back % FACTORS.length]!) / 5) * 5
      const [g, s, e, o] = split(total, [35, 25, 20, 20]) as [number, number, number, number]
      days.push({
        date,
        byApp: appsFromGroups({ g, s, e, o }),
        byDomain: domainsOf(split(Math.round(total * 0.3), [5, 3, 2, 1, 1])),
      })
    }
  }
  return days
}

// ---- Yêu cầu, lệnh, nhật ký ----------------------------------------------

function createRequests(): ChildRequest[] {
  return [
    { id: 'req-revoke', childId: 'child-an', deviceId: 'device-an-pc', kind: 'revoke', createdAt: ago(10), note: 'Con muốn tự quản lý thời gian.', status: 'pending' },
    { id: 'req-1', childId: 'child-an', deviceId: 'device-an-pc', kind: 'time', createdAt: ago(5), minutes: 30, reason: 'Làm bài tập', status: 'pending' },
    { id: 'req-2', childId: 'child-an', deviceId: 'device-an-pc', kind: 'time', createdAt: ago(22), minutes: 15, reason: 'Chưa xong bài học', status: 'pending' },
    { id: 'req-app', childId: 'child-an', deviceId: 'device-an-pc', kind: 'app', createdAt: ago(35), appId: 'app-game-a', minutes: 15, reason: 'Chơi cùng bạn', status: 'pending' },
    { id: 'req-p1', childId: 'child-an', deviceId: 'device-an-pc', kind: 'time', createdAt: '2026-10-22T17:43:00', minutes: 15, reason: 'Chưa xong bài học', status: 'approved', decidedAt: '2026-10-22T18:05:00', grantedMinutes: 15, commandId: 'cmd-1' },
    { id: 'req-p2', childId: 'child-an', deviceId: 'device-an-pc', kind: 'app', createdAt: '2026-10-22T17:44:00', appId: 'app-video', minutes: 20, reason: 'Làm bài tập', status: 'approved', decidedAt: '2026-10-22T17:50:00', commandId: 'cmd-2' },
    { id: 'req-p3', childId: 'child-an', deviceId: 'device-an-pc', kind: 'time', createdAt: '2026-10-21T20:05:00', minutes: 30, reason: 'Chơi cùng bạn', status: 'rejected', decidedAt: '2026-10-21T20:10:00', parentMessage: 'Đã khuya rồi, mai nhé.' },
    { id: 'req-p4', childId: 'child-an', deviceId: 'device-an-pc', kind: 'time', createdAt: '2026-10-20T19:35:00', minutes: 30, reason: 'Làm bài tập', status: 'approved', decidedAt: '2026-10-20T19:40:00', grantedMinutes: 30, commandId: 'cmd-3' },
  ]
}

function createCommands(): Command[] {
  return [
    { id: 'cmd-1', deviceId: 'device-an-pc', kind: 'grant-time', state: 'applied', createdAt: '2026-10-22T18:05:00', appliedAt: '2026-10-22T18:05:00', requestId: 'req-p1', minutes: 15 },
    { id: 'cmd-2', deviceId: 'device-an-pc', kind: 'open-app', state: 'applied', createdAt: '2026-10-22T17:50:00', appliedAt: '2026-10-22T17:50:00', requestId: 'req-p2', appId: 'app-video', minutes: 20 },
    { id: 'cmd-3', deviceId: 'device-an-pc', kind: 'grant-time', state: 'failed', createdAt: '2026-10-20T19:40:00', requestId: 'req-p4', minutes: 30 },
  ]
}

function createAudit(): AuditEntry[] {
  const rows: Omit<AuditEntry, 'id'>[] = [
    { at: '2026-10-01T20:12:00', actor: 'parent', childId: 'child-an', action: 'Đồng ý ghép nối', detail: 'Máy tính của An' },
    { at: '2026-10-01T20:15:00', actor: 'child', childId: 'child-an', action: 'Đồng ý ghép nối', detail: 'Máy tính của An' },
    { at: '2026-10-20T03:00:00', actor: 'system', childId: 'child-an', action: 'Xóa dữ liệu cũ', detail: 'Dữ liệu quá 90 ngày' },
    { at: '2026-10-20T18:30:00', actor: 'child', childId: 'child-an', action: 'Gỡ app', detail: 'Laptop của An' },
    { at: '2026-10-20T19:40:00', actor: 'parent', childId: 'child-an', action: 'Duyệt yêu cầu', detail: '+30 phút cho Bé An' },
    { at: '2026-10-21T20:10:00', actor: 'parent', childId: 'child-an', action: 'Từ chối yêu cầu', detail: '+30 phút · Chơi cùng bạn' },
    { at: '2026-10-21T21:10:00', actor: 'parent', childId: 'child-an', action: 'Đổi quota', detail: 'T7: 4 giờ → 5 giờ' },
    { at: '2026-10-21T21:10:00', actor: 'system', childId: 'child-an', action: 'Gửi chính sách mới', detail: 'Máy tính của An' },
    { at: '2026-10-22T17:43:00', actor: 'child', childId: 'child-an', action: 'Gửi yêu cầu xin thêm giờ', detail: '+15 phút · Chưa xong bài học' },
    { at: '2026-10-22T17:50:00', actor: 'parent', childId: 'child-an', action: 'Duyệt yêu cầu', detail: 'Mở Trình phát video 20 phút' },
    { at: '2026-10-22T18:05:00', actor: 'parent', childId: 'child-an', action: 'Duyệt yêu cầu', detail: '+15 phút cho Bé An' },
    { at: '2026-10-22T19:40:00', actor: 'parent', childId: 'child-an', action: 'Xem báo cáo', detail: 'Bé An · 7 ngày' },
    { at: ago(35), actor: 'child', childId: 'child-an', action: 'Gửi yêu cầu xin mở ứng dụng', detail: 'Trò chơi A · 15 phút · Chơi cùng bạn' },
    { at: ago(22), actor: 'child', childId: 'child-an', action: 'Gửi yêu cầu xin thêm giờ', detail: '+15 phút · Chưa xong bài học' },
    { at: ago(10), actor: 'child', childId: 'child-an', action: 'Gửi yêu cầu thu hồi đồng thuận', detail: 'Máy tính của An' },
    { at: ago(5), actor: 'child', childId: 'child-an', action: 'Gửi yêu cầu xin thêm giờ', detail: '+30 phút · Làm bài tập' },
  ]
  return rows
    .sort((a, b) => a.at.localeCompare(b.at))
    .map((row, i) => ({ id: `aud-${i + 1}`, ...row }))
}

function createDevices(): Device[] {
  return [
    {
      id: 'device-an-pc',
      childId: 'child-an',
      name: 'Máy tính của An',
      os: 'Windows 11',
      status: 'online',
      lastSeen: ago(1),
      consent: { parentAt: '2026-10-01T20:12:00', childAt: '2026-10-01T20:15:00' },
    },
    {
      id: 'device-an-laptop',
      childId: 'child-an',
      name: 'Laptop của An',
      os: 'Windows 10',
      status: 'uninstalled',
      lastSeen: '2026-10-20T18:30:00',
      consent: {},
    },
    {
      id: 'device-minh-pc',
      childId: 'child-minh',
      name: 'Máy tính chung',
      os: 'Windows 11',
      status: 'pending',
      lastSeen: '',
      consent: { parentAt: ago(12) },
    },
  ]
}

/** Dữ liệu ban đầu. Mỗi lần gọi trả về một bản mới hoàn toàn, nên sửa bản này không ảnh hưởng bản khác. */
export function createSeed(): AppState {
  return {
    version: 1,
    now: SEED_NOW,
    accounts: [
      { phone: '0912345678', username: 'an.me', password: 'matkhau123', displayName: 'Phụ huynh của An' },
    ],
    sessionUser: undefined,
    selectedChildId: 'child-an',
    children: [
      { id: 'child-an', name: 'Bé An', birthYear: 2015 },
      { id: 'child-minh', name: 'Bé Minh', birthYear: 2018 },
    ],
    devices: createDevices(),
    policies: { 'child-an': createPolicyAn(), 'child-minh': createDefaultPolicy() },
    domainCategories: { ...DEMO_DOMAIN_CATEGORIES },
    usage: { 'child-an': createUsageAn(), 'child-minh': [] },
    requests: createRequests(),
    commands: createCommands(),
    audit: createAudit(),
    pairing: {
      code: '483915',
      expiresAt: addMinutes(SEED_NOW, 10),
      childId: 'child-minh',
      deviceId: 'device-minh-pc',
      state: 'waiting',
    },
    deletions: [],
  }
}
