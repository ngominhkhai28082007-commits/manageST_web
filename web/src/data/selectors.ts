import { addMinutes, dateOf, dayKeyOf, formatClock, formatDate, formatDuration, minuteOfDay, minutesOfDay, shiftDays } from '../lib/time.ts'
import { isScheduleActive } from './schedule.ts'
import { REPORT_GROUPS, reportGroupOf } from './types.ts'
import type { AppState, AuditEntry, ChildRequest, Device, ReportGroup, UsageDay } from './types.ts'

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

/** Số phút còn lại hôm nay. Dùng quá quota thì là 0, không bao giờ âm. */
export function remainingToday(s: AppState, childId: string): number {
  return Math.max(0, quotaToday(s, childId) - usedToday(s, childId))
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

function daysOfRange(s: AppState, childId: string, range: 'today' | '7d'): UsageDay[] {
  const dates = new Set(dateRange(s, range === 'today' ? 1 : 7))
  return (s.usage[childId] ?? []).filter((u) => dates.has(u.date))
}

/** Ứng dụng dùng nhiều nhất. `share` là tỉ lệ trên tổng thời gian dùng trong khoảng đó (0 đến 1). */
export function topApps(s: AppState, childId: string, range: 'today' | '7d', limit: number): TopApp[] {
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

export function topDomains(s: AppState, childId: string, range: 'today' | '7d', limit: number): TopDomain[] {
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
  return null
}

export type ChildDashboard = {
  used: number
  quota: number
  remaining: number
  topApps: TopApp[]
  topDomains: TopDomain[]
  last7: DayUsage[]
  requests: ChildRequest[]
  parentViews: AuditEntry[]
  lastSyncLabel: string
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
  const device = primaryDevice(s, childId)
  return {
    used: usedToday(s, childId),
    quota: quotaToday(s, childId),
    remaining: remainingToday(s, childId),
    topApps: topApps(s, childId, 'today', 4),
    topDomains: topDomains(s, childId, 'today', 4),
    last7: usageByDay(s, childId, 7),
    requests: s.requests.filter((r) => r.childId === childId && r.kind !== 'revoke'),
    parentViews: parentViewsOfChild(s, childId),
    lastSyncLabel: device?.lastSeen ? formatClock(device.lastSeen) : '',
  }
}
