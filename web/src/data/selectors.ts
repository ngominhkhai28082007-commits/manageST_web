import { addMinutes, dateOf, dayKeyOf, formatClock, formatDate, formatDuration, minuteOfDay, minutesOfDay, shiftDays } from '../lib/time.ts'
import { categoryOf } from './categories.ts'
import { isScheduleActive } from './schedule.ts'
import { REPORT_GROUPS, reportGroupOf } from './types.ts'
import type { AppGroup, AppState, AuditEntry, ChildRequest, Device, DomainCategory, Mission, Policy, ReportGroup, UsageDay } from './types.ts'
import { normalizeDomain } from './validation.ts'

// Mọi màn hình chỉ đọc dữ liệu qua các hàm ở đây. Màn Tổng quan của phụ huynh và Màn hình minh bạch
// của trẻ cùng gọi getChildDashboard, nên trẻ luôn thấy đúng những gì phụ huynh thấy (Quy định 4).

/** Máy đang cài app và đang ghi dữ liệu (kể cả khi tạm mất mạng). */
export function isDeviceActive(d: Device): boolean {
  return d.status === 'online' || d.status === 'offline'
}

/** Máy đang dùng để gửi lệnh cho trẻ: máy đang hoạt động đầu tiên của trẻ đó. */
export function primaryDevice(s: AppState, childId: string): Device | undefined {
  return s.devices.find((d) => d.childId === childId && isDeviceActive(d))
}

/** Lần đồng bộ gần nhất của bất kỳ máy đang hoạt động nào của trẻ (giống máy chủ), không chỉ máy đầu tiên. */
export function lastSeenOf(s: AppState, childId: string): string | undefined {
  return s.devices
    .filter((d) => d.childId === childId && isDeviceActive(d) && d.lastSeen)
    .reduce<string | undefined>((latest, d) => (latest === undefined || d.lastSeen! > latest ? d.lastSeen : latest), undefined)
}

const sum = (values: Iterable<number>): number => {
  let total = 0
  for (const v of values) total += v
  return total
}

function usageOf(s: AppState, childId: string, date: string): UsageDay | undefined {
  return s.usage[childId]?.find((u) => u.date === date)
}

/** Quota của hôm nay, gồm cả số phút phụ huynh đã cho thêm (và máy trẻ đã áp dụng). */
export function quotaToday(s: AppState, childId: string): number {
  const policy = s.policies[childId]
  if (!policy) return 0
  return policy.dailyQuota[dayKeyOf(s.now)] + policy.bonusToday
}

export function usedToday(s: AppState, childId: string): number {
  const day = usageOf(s, childId, dateOf(s.now))
  return day ? sum(Object.values(day.byApp)) : 0
}

/** Phút tính vào quota chung hôm nay: bỏ các nhóm "không tính vào quota" (đề F1.6). Giống máy chủ và agent. */
export function countedToday(s: AppState, childId: string): number {
  const policy = s.policies[childId]
  const free = new Set(policy?.quotaFreeGroups ?? [])
  const day = usageOf(s, childId, dateOf(s.now))
  if (!day) return 0
  if (free.size === 0) return sum(Object.values(day.byApp))
  const groupOf = new Map((policy?.apps ?? []).map((a) => [a.id, a.group]))
  return sum(Object.entries(day.byApp).map(([app, minutes]) => (free.has(groupOf.get(app) as AppGroup) ? 0 : minutes)))
}

/** Bộ đếm riêng của một nhóm ứng dụng hôm nay (đề F1.6). */
export function groupUsedToday(s: AppState, childId: string, group: AppGroup): number {
  const members = new Set((s.policies[childId]?.apps ?? []).filter((a) => a.group === group).map((a) => a.id))
  const day = usageOf(s, childId, dateOf(s.now))
  return day ? sum(Object.entries(day.byApp).map(([app, minutes]) => (members.has(app) ? minutes : 0))) : 0
}

/** Số phút còn lại hôm nay. Dùng quá quota thì là 0, không bao giờ âm. */
export function remainingToday(s: AppState, childId: string): number {
  return Math.max(0, quotaToday(s, childId) - countedToday(s, childId))
}

function dateRange(s: AppState, days: number): string[] {
  const today = dateOf(s.now)
  return Array.from({ length: days }, (_, i) => shiftDays(today, i - (days - 1)))
}

export type DayUsage = {
  date: string
  label: string
  minutes: number
  byGroup: Record<ReportGroup, number>
  quota: number
}

/** Số phút dùng theo từng ngày trong 7 hoặc 30 ngày gần nhất. Ngày chưa có dữ liệu được tính là 0 phút. */
export function usageByDay(s: AppState, childId: string, days: 7 | 30): DayUsage[] {
  const policy = s.policies[childId]
  const appGroup = new Map((policy?.apps ?? []).map((a) => [a.id, reportGroupOf(a.group)]))
  const today = dateOf(s.now)

  return dateRange(s, days).map((date) => {
    const byGroup = Object.fromEntries(REPORT_GROUPS.map((g) => [g, 0])) as Record<ReportGroup, number>
    const day = usageOf(s, childId, date)
    for (const [appId, minutes] of Object.entries(day?.byApp ?? {})) {
      byGroup[appGroup.get(appId) ?? 'Khác'] += minutes
    }
    const dayKey = dayKeyOf(`${date}T00:00:00`)
    const isToday = date === today
    const baseQuota = policy ? policy.dailyQuota[dayKey] : 0
    return {
      date,
      label: isToday ? 'Hôm nay' : days === 7 ? dayKey : formatDate(`${date}T00:00:00`),
      minutes: sum(Object.values(byGroup)),
      byGroup,
      quota: baseQuota + (isToday && policy ? policy.bonusToday : 0),
    }
  })
}

export type TopApp = { appId: string; name: string; minutes: number; share: number }

export type UsageRange = 'today' | '7d' | '30d'
const RANGE_DAYS: Record<UsageRange, number> = { today: 1, '7d': 7, '30d': 30 }

function daysOfRange(s: AppState, childId: string, range: UsageRange): UsageDay[] {
  const dates = new Set(dateRange(s, RANGE_DAYS[range]))
  return (s.usage[childId] ?? []).filter((u) => dates.has(u.date))
}

/** Số lần bị chặn trong khoảng (đề F3.2). Cùng con số cho dashboard phụ huynh và Màn hình minh bạch của trẻ. */
export function blockedCount(s: AppState, childId: string, range: UsageRange): number {
  return sum(daysOfRange(s, childId, range).map((u) => u.blocked ?? 0))
}

/** Đề (F3.2): top 10 ứng dụng và top 10 tên miền. Server dùng cùng con số (`TOP_LIMIT`). */
export const TOP_LIMIT = 10

/** Ứng dụng dùng nhiều nhất. `share` là tỉ lệ trên tổng thời gian dùng trong khoảng đó (0 đến 1). */
export function topApps(s: AppState, childId: string, range: UsageRange, limit: number): TopApp[] {
  const totals = new Map<string, number>()
  for (const day of daysOfRange(s, childId, range)) {
    for (const [appId, minutes] of Object.entries(day.byApp)) {
      totals.set(appId, (totals.get(appId) ?? 0) + minutes)
    }
  }
  const names = new Map((s.policies[childId]?.apps ?? []).map((a) => [a.id, a.name]))
  const all = sum(totals.values())
  return [...totals.entries()]
    .filter(([, minutes]) => minutes > 0)
    .map(([appId, minutes]) => ({ appId, name: names.get(appId) ?? appId, minutes, share: all > 0 ? minutes / all : 0 }))
    .sort((a, b) => b.minutes - a.minutes || a.name.localeCompare(b.name, 'vi'))
    .slice(0, limit)
}

export type TopDomain = { domain: string; minutes: number }

export function topDomains(s: AppState, childId: string, range: UsageRange, limit: number): TopDomain[] {
  const totals = new Map<string, number>()
  for (const day of daysOfRange(s, childId, range)) {
    for (const [domain, minutes] of Object.entries(day.byDomain)) {
      totals.set(domain, (totals.get(domain) ?? 0) + minutes)
    }
  }
  return [...totals.entries()]
    .filter(([, minutes]) => minutes > 0)
    .map(([domain, minutes]) => ({ domain, minutes }))
    .sort((a, b) => b.minutes - a.minutes || a.domain.localeCompare(b.domain))
    .slice(0, limit)
}

/** Yêu cầu đang chờ. Thu hồi đồng thuận luôn đứng đầu, sau đó từ mới đến cũ. */
export function pendingRequests(s: AppState, childId?: string): ChildRequest[] {
  return s.requests
    .filter((r) => r.status === 'pending' && (childId === undefined || r.childId === childId))
    .sort((a, b) => {
      const rank = (r: ChildRequest) => (r.kind === 'revoke' ? 0 : 1)
      return rank(a) - rank(b) || b.createdAt.localeCompare(a.createdAt)
    })
}

/** Yêu cầu đã xử lý (đã duyệt, từ chối, hủy hoặc xác nhận), mới nhất trước. */
export function handledRequests(s: AppState, childId?: string): ChildRequest[] {
  return s.requests
    .filter((r) => r.status !== 'pending' && (childId === undefined || r.childId === childId))
    .sort((a, b) => (b.decidedAt ?? b.createdAt).localeCompare(a.decidedAt ?? a.createdAt))
}

/** Toàn bộ nhật ký về một trẻ, mới nhất trước. */
export function auditForChild(s: AppState, childId: string): AuditEntry[] {
  return s.audit.filter((e) => e.childId === childId).reverse()
}

/** Những lần phụ huynh xem hoặc thay đổi dữ liệu của trẻ, mới nhất trước. Trẻ xem được danh sách này. */
export function parentViewsOfChild(s: AppState, childId: string): AuditEntry[] {
  return auditForChild(s, childId).filter((e) => e.actor === 'parent')
}

/** Giờ khóa máy sắp tới trong hôm nay. Trả null nếu hôm nay không còn khung khóa nào hoặc máy đang bị khóa. */
export function nextLock(s: AppState, childId: string): { name: string; at: string } | null {
  const policy = s.policies[childId]
  if (!policy) return null
  const today = dayKeyOf(s.now)
  const nowMin = minuteOfDay(s.now)
  const locks = policy.schedules.filter((sch) => sch.kind === 'lock' && sch.days.includes(today))
  if (locks.some((sch) => isScheduleActive(sch, s.now))) return null
  const upcoming = locks
    .filter((sch) => minutesOfDay(sch.from) > nowMin)
    .sort((a, b) => minutesOfDay(a.from) - minutesOfDay(b.from))[0]
  return upcoming ? { name: upcoming.name, at: upcoming.from } : null
}

/** Lý do một ứng dụng đang bị chặn. null nghĩa là dùng được. `until` là null nếu bị chặn không có hạn. */
export function activeAppBlock(
  s: AppState,
  childId: string,
  appId: string,
): { reason: string; until: string | null } | null {
  const policy = s.policies[childId]
  const app = policy?.apps.find((a) => a.id === appId)
  if (!policy || !app) return null

  // Phụ huynh đã duyệt cho mở trong N phút thì tạm thời không bị chặn.
  const temporarilyAllowed = s.commands.some(
    (c) =>
      c.kind === 'open-app' &&
      c.appId === appId &&
      c.state === 'applied' &&
      c.appliedAt !== undefined &&
      addMinutes(c.appliedAt, c.minutes ?? 0) > s.now &&
      s.devices.find((d) => d.id === c.deviceId)?.childId === childId,
  )
  if (temporarilyAllowed) return null

  if (app.rule === 'block') return { reason: 'Bố mẹ đã chặn ứng dụng này.', until: null }
  if (pauseEnd(s, childId)) return null // tạm nghỉ chỉ bỏ giới hạn thời gian

  const schedule = app.blockedBy ? policy.schedules.find((sch) => sch.id === app.blockedBy) : undefined
  if (schedule && isScheduleActive(schedule, s.now)) {
    const what = schedule.kind === 'block-games' && app.group === 'Trò chơi' ? 'trò chơi' : 'ứng dụng này'
    return { reason: `${schedule.name}: chặn ${what} từ ${schedule.from} đến ${schedule.to}.`, until: schedule.to }
  }

  if (app.rule === 'limit' && app.limitMinutes !== undefined) {
    const usedToday = usageOf(s, childId, dateOf(s.now))?.byApp[app.id] ?? 0
    if (usedToday >= app.limitMinutes) {
      return { reason: `Bạn đã dùng hết ${formatDuration(app.limitMinutes)} hôm nay cho ứng dụng này.`, until: '00:00' }
    }
  }
  const budget = policy.groupBudgets?.[app.group]
  if (budget !== undefined && groupUsedToday(s, childId, app.group) >= budget) {
    return { reason: `Bạn đã dùng hết ${formatDuration(budget)} hôm nay cho nhóm ${app.group}.`, until: '00:00' }
  }
  return null
}

export type ChildDashboard = {
  used: number
  quota: number
  remaining: number
  topApps: TopApp[]
  topDomains: TopDomain[]
  /** Cùng hai danh sách trên nhưng tính trong 7 ngày gần nhất (tab "7 ngày" của trẻ, màn Báo cáo của phụ huynh). */
  topApps7d: TopApp[]
  topDomains7d: TopDomain[]
  /** 30 ngày: màn Báo cáo của phụ huynh có tab 30 ngày, nên Màn hình minh bạch của trẻ cũng phải có đúng chừng đó (Quy định 4). */
  last30: DayUsage[]
  topApps30d: TopApp[]
  topDomains30d: TopDomain[]
  last7: DayUsage[]
  requests: ChildRequest[]
  parentViews: AuditEntry[]
  lastSyncLabel: string
  /** Số lần bị chặn hôm nay, 7 ngày, 30 ngày (đề F3.2). */
  blockedToday: number
  blocked7d: number
  blocked30d: number
}

/** Còn lệnh nào đang đi xuống một máy online không? Nếu không thì không cần chạy đồng hồ đẩy lệnh. */
export function hasRunnableCommand(s: AppState): boolean {
  return s.commands.some(
    (c) =>
      (c.state === 'sent' || c.state === 'received') &&
      s.devices.find((d) => d.id === c.deviceId)?.status === 'online',
  )
}

/** Một nguồn dữ liệu duy nhất cho Tổng quan (phụ huynh) và Màn hình minh bạch (trẻ). */
export function getChildDashboard(s: AppState, childId: string): ChildDashboard {
  const lastSeen = lastSeenOf(s, childId)
  return {
    used: usedToday(s, childId),
    quota: quotaToday(s, childId),
    remaining: remainingToday(s, childId),
    topApps: topApps(s, childId, 'today', TOP_LIMIT),
    topDomains: topDomains(s, childId, 'today', TOP_LIMIT),
    topApps7d: topApps(s, childId, '7d', TOP_LIMIT),
    topDomains7d: topDomains(s, childId, '7d', TOP_LIMIT),
    last30: usageByDay(s, childId, 30),
    topApps30d: topApps(s, childId, '30d', TOP_LIMIT),
    topDomains30d: topDomains(s, childId, '30d', TOP_LIMIT),
    last7: usageByDay(s, childId, 7),
    requests: s.requests.filter((r) => r.childId === childId && r.kind !== 'revoke'),
    parentViews: parentViewsOfChild(s, childId),
    lastSyncLabel: lastSeen ? formatClock(lastSeen) : '',
    blockedToday: blockedCount(s, childId, 'today'),
    blocked7d: blockedCount(s, childId, '7d'),
    blocked30d: blockedCount(s, childId, '30d'),
  }
}

// ---- Khóa máy, nhắc giờ, chặn tên miền, so sánh kỳ báo cáo ---------------------------------

/** `domain` là chính `entry` hay tên miền con của nó? "www.facebook.com" thuộc "facebook.com"; "notfacebook.com" thì không, vì thiếu dấu chấm ở ranh giới. */
function isSameOrSubdomain(domain: string, entry: string): boolean {
  return domain === entry || domain.endsWith(`.${entry}`)
}

/**
 * Tên miền này đang bị chặn với trẻ không? Chế độ "chặn danh sách" chặn các tên miền trong danh sách và mọi tên miền con của chúng,
 * rồi chặn theo nhóm (đề F2.4) trừ các ngoại lệ "luôn cho phép". "Chỉ cho phép" chặn mọi tên miền không thuộc danh sách
 * (tên miền con của một mục được phép thì cũng được phép), nhóm không áp dụng. Cùng thuật toán với agent (domain_filter.is_blocked).
 */
export function isDomainBlocked(s: AppState, childId: string, domain: string): boolean {
  const policy = s.policies[childId]
  if (!policy) return false
  return domainBlockReason(policy, s.domainCategories, domain) !== null
}

/** Vì sao tên miền bị chặn: nằm trong danh sách, thuộc một nhóm bị chặn, hay không bị chặn (null). */
export function domainBlockReason(
  policy: Policy,
  table: Record<string, DomainCategory>,
  domain: string,
): { kind: 'list' } | { kind: 'category'; category: DomainCategory } | null {
  const d = normalizeDomain(domain)
  const listed = policy.domains.some((entry) => isSameOrSubdomain(d, entry))
  if (policy.domainMode === 'allowlist') return listed ? null : { kind: 'list' }
  if (listed) return { kind: 'list' }
  if (policy.allowDomains.some((entry) => isSameOrSubdomain(d, entry))) return null
  const category = categoryOf(d, table)
  return policy.categoryRules[category] === 'block' ? { kind: 'category', category } : null
}

export type LockInfo =
  | {
      /** quota: dùng hết giờ hôm nay. schedule: đang trong khung giờ khóa máy (giờ ngủ). */
      reason: 'quota' | 'schedule'
      /** Lúc máy dùng lại được. */
      unlockAt: string
    }
  /** Phụ huynh bấm "Khóa ngay": không có giờ mở lại, máy mở khi phụ huynh mở khóa. */
  | { reason: 'parent'; unlockAt: null }

const MINUTES_PER_HOUR = 60
const LOOKAHEAD_MINUTES = 48 * MINUTES_PER_HOUR

/**
 * Tìm phút đầu tiên (kể từ `fromIso`) mà máy dùng lại được: ngoài mọi khung khóa máy, và ngày đó còn quota.
 * Quota chỉ được cấp lại khi sang ngày mới, nên nếu hôm nay đã hết quota thì chỉ xét từ nửa đêm trở đi.
 */
function findUnlock(s: AppState, childId: string, fromIso: string, quotaGoneToday: boolean): string | null {
  const policy = s.policies[childId]
  if (!policy) return null
  const startDate = dateOf(fromIso)
  const locks = policy.schedules.filter((sch) => sch.kind === 'lock')
  for (let m = 1; m <= LOOKAHEAD_MINUTES; m += 1) {
    const t = addMinutes(fromIso, m)
    const sameDay = dateOf(t) === startDate
    const quotaLocked = sameDay ? quotaGoneToday : policy.dailyQuota[dayKeyOf(t)] <= 0
    if (!quotaLocked && !locks.some((sch) => isScheduleActive(sch, t))) return t
  }
  return null
}

/** Nhiệm vụ của một trẻ để hiện: chờ duyệt trước, rồi đang làm, rồi vài nhiệm vụ đã thưởng gần nhất. Bỏ nhiệm vụ đã hủy. */
export function missionsOf(s: AppState, childId: string, approvedShown = 5): Mission[] {
  const mine = (s.missions ?? []).filter((m) => m.childId === childId)
  const by = (status: Mission['status']) => mine.filter((m) => m.status === status).sort((x, y) => x.createdAt.localeCompare(y.createdAt))
  return [...by('done'), ...by('open'), ...by('approved').reverse().slice(0, approvedShown)]
}

/** "Tạm nghỉ của phụ huynh" kéo dài chừng này phút (đề F4, điểm cộng), khớp máy chủ (`children.PAUSE_MINUTES`). */
export const PAUSE_MINUTES = 120

/**
 * Lúc hết "tạm nghỉ của phụ huynh" nếu một máy của trẻ đang tạm nghỉ, không thì null. Trong lúc tạm nghỉ không tính giới hạn thời gian
 * (quota, giờ khóa, giới hạn ứng dụng, ngân sách nhóm); ứng dụng bị chặn hẳn vẫn bị chặn. Giống agent (`policy._paused`).
 */
export function pauseEnd(s: AppState, childId: string): string | null {
  const ends = s.devices
    .filter((d) => d.childId === childId && isDeviceActive(d) && d.pausedUntil !== undefined && d.pausedUntil > s.now)
    .map((d) => d.pausedUntil as string)
  return ends.sort().at(-1) ?? null
}

/** Máy đang bị khóa không (hết quota hoặc tới giờ khóa), và khi nào dùng lại được. null nghĩa là đang dùng được. */
export function lockInfo(s: AppState, childId: string): LockInfo | null {
  // Lệnh khẩn của phụ huynh thắng mọi lý do khác, giống agent (policy.evaluate).
  if (s.devices.some((d) => d.childId === childId && d.parentLocked && isDeviceActive(d))) return { reason: 'parent', unlockAt: null }
  if (pauseEnd(s, childId)) return null
  const policy = s.policies[childId]
  if (!policy) return null
  const quotaGone = remainingToday(s, childId) === 0
  const scheduleLocked = policy.schedules.some((sch) => sch.kind === 'lock' && isScheduleActive(sch, s.now))
  if (!quotaGone && !scheduleLocked) return null
  const unlockAt = findUnlock(s, childId, s.now, quotaGone)
  return unlockAt ? { reason: scheduleLocked && !quotaGone ? 'schedule' : 'quota', unlockAt } : null
}

export type Reminder =
  | { kind: 'lock'; minutes: number; name: string; at: string; unlockAt: string | null }
  | { kind: 'quota'; minutes: number }

/** Lời nhắc sắp tới giờ khóa hoặc sắp hết quota, theo số phút "Nhắc trẻ trước" của phụ huynh. null nếu chưa cần nhắc hoặc đã tắt nhắc. */
export function activeReminder(s: AppState, childId: string): Reminder | null {
  const policy = s.policies[childId]
  if (!policy || policy.reminderMinutes <= 0 || lockInfo(s, childId) || pauseEnd(s, childId)) return null

  const lock = nextLock(s, childId)
  if (lock) {
    const minutes = minutesOfDay(lock.at) - minuteOfDay(s.now)
    if (minutes > 0 && minutes <= policy.reminderMinutes) {
      const lockStart = `${dateOf(s.now)}T${lock.at}:00`
      return { kind: 'lock', minutes, name: lock.name, at: lock.at, unlockAt: findUnlock(s, childId, lockStart, false) }
    }
  }
  const remaining = remainingToday(s, childId)
  return remaining > 0 && remaining <= policy.reminderMinutes ? { kind: 'quota', minutes: remaining } : null
}

function minutesInDates(s: AppState, childId: string, dates: Set<string>): number {
  return sum((s.usage[childId] ?? []).filter((u) => dates.has(u.date)).flatMap((u) => Object.values(u.byApp)))
}

/** Tổng số phút dùng trong `days` ngày gần nhất và trong `days` ngày liền trước đó, để so sánh ("ít hơn tuần trước 12 phút"). */
export function periodComparison(s: AppState, childId: string, days: 7 | 30): { total: number; previous: number } {
  const today = dateOf(s.now)
  const current = new Set(Array.from({ length: days }, (_, i) => shiftDays(today, -i)))
  const before = new Set(Array.from({ length: days }, (_, i) => shiftDays(today, -days - i)))
  return { total: minutesInDates(s, childId, current), previous: minutesInDates(s, childId, before) }
}
