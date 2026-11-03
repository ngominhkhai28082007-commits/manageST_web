import { describe, expect, it } from 'vitest'
import { createSeed } from './seed.ts'
import {
  activeAppBlock,
  auditForChild,
  getChildDashboard,
  handledRequests,
  nextLock,
  parentViewsOfChild,
  pendingRequests,
  quotaToday,
  remainingToday,
  topApps,
  topDomains,
  usageByDay,
  usedToday,
} from './selectors.ts'

describe('quota và thời gian còn lại', () => {
  const s = createSeed()
  it('khớp wireframe: dùng 2g15 trên quota 4g, còn 1g45', () => {
    expect(usedToday(s, 'child-an')).toBe(135)
    expect(quotaToday(s, 'child-an')).toBe(240)
    expect(remainingToday(s, 'child-an')).toBe(105)
  })
  it('dùng quá quota thì còn lại là 0, không âm', () => {
    const over = structuredClone(s)
    over.usage['child-an']!.at(-1)!.byApp['app-browser']! += 200
    expect(remainingToday(over, 'child-an')).toBe(0)
  })
  it('trẻ chưa có dữ liệu thì dùng 0 phút', () => {
    expect(usedToday(s, 'child-minh')).toBe(0)
    expect(remainingToday(s, 'child-minh')).toBe(120)
  })
  it('trẻ không tồn tại thì quota 0 chứ không báo lỗi', () => {
    expect(quotaToday(s, 'khong-co')).toBe(0)
    expect(remainingToday(s, 'khong-co')).toBe(0)
  })
  it('quota ngày cuối tuần lấy theo thứ trong tuần', () => {
    const sat = { ...s, now: '2026-10-24T10:00:00' }
    expect(quotaToday(sat, 'child-an')).toBe(300)
  })
})

describe('thống kê theo ngày', () => {
  const s = createSeed()
  it('7 ngày từ T6 đến hôm nay đúng số liệu báo cáo', () => {
    const week = usageByDay(s, 'child-an', 7)
    expect(week.map((d) => d.minutes)).toEqual([210, 270, 240, 150, 180, 225, 135])
    expect(week.map((d) => d.label)).toEqual(['T6', 'T7', 'CN', 'T2', 'T3', 'T4', 'Hôm nay'])
    expect(week.map((d) => d.quota)).toEqual([240, 300, 300, 240, 240, 240, 240])
  })
  it('chia đúng bốn nhóm: tổng bảy ngày là 8g13 / 5g53 / 4g42 / 4g42', () => {
    const week = usageByDay(s, 'child-an', 7)
    const total = (g: 'Trò chơi' | 'Học tập' | 'Giải trí' | 'Khác') => week.reduce((a, d) => a + d.byGroup[g], 0)
    expect(total('Trò chơi')).toBe(493)
    expect(total('Học tập')).toBe(353)
    expect(total('Giải trí')).toBe(282)
    expect(total('Khác')).toBe(282)
  })
  it('30 ngày có đủ 30 cột và ngày cuối là hôm nay', () => {
    const month = usageByDay(s, 'child-an', 30)
    expect(month).toHaveLength(30)
    expect(month.at(-1)).toMatchObject({ label: 'Hôm nay', minutes: 135 })
    expect(month.every((d) => d.minutes > 0)).toBe(true)
  })
  it('trẻ chưa có dữ liệu thì mọi cột là 0 (báo cáo rỗng)', () => {
    expect(usageByDay(s, 'child-minh', 7).every((d) => d.minutes === 0)).toBe(true)
  })
})

describe('ứng dụng và tên miền dùng nhiều nhất', () => {
  const s = createSeed()
  it('hôm nay: 50 / 40 / 25 / 20 phút', () => {
    const apps = topApps(s, 'child-an', 'today', 4)
    expect(apps.map((a) => a.minutes)).toEqual([50, 40, 25, 20])
    expect(apps.map((a) => a.name)).toEqual(['Trò chơi A', 'Trình duyệt', 'Học trực tuyến', 'Trình phát video'])
    expect(apps[0]!.share).toBeCloseTo(50 / 135)
  })
  it('giới hạn số dòng trả về', () => {
    expect(topApps(s, 'child-an', 'today', 2)).toHaveLength(2)
  })
  it('tên miền 7 ngày khớp báo cáo', () => {
    expect(topDomains(s, 'child-an', '7d', 5)).toEqual([
      { domain: 'hoctructuyen.example', minutes: 130 },
      { domain: 'tintuc.example', minutes: 65 },
      { domain: 'video.example', minutes: 58 },
      { domain: 'tracuu.example', minutes: 31 },
      { domain: 'bando.example', minutes: 20 },
    ])
  })
  it('hôm nay: bốn tên miền', () => {
    expect(topDomains(s, 'child-an', 'today', 5).map((d) => d.minutes)).toEqual([35, 18, 12, 6])
  })
})

describe('yêu cầu và nhật ký', () => {
  const s = createSeed()
  it('đang chờ: thu hồi đứng đầu, rồi mới đến cũ', () => {
    const pending = pendingRequests(s, 'child-an')
    expect(pending.map((r) => r.id)).toEqual(['req-revoke', 'req-1', 'req-2', 'req-app'])
    expect(pending.filter((r) => r.kind === 'time')).toHaveLength(2)
  })
  it('đã xử lý có đủ duyệt, từ chối, và lệnh thất bại', () => {
    expect(handledRequests(s, 'child-an').map((r) => r.id)).toEqual(['req-p1', 'req-p2', 'req-p3', 'req-p4'])
  })
  it('nhật ký mới nhất trước, và phụ huynh xem được đúng phần của mình', () => {
    const audit = auditForChild(s, 'child-an')
    expect(audit[0]!.at >= audit.at(-1)!.at).toBe(true)
    expect(parentViewsOfChild(s, 'child-an').every((e) => e.actor === 'parent')).toBe(true)
  })
})

describe('khóa máy và chặn ứng dụng', () => {
  const s = createSeed()
  it('giờ ngủ sắp tới là 21:00', () => {
    expect(nextLock(s, 'child-an')).toEqual({ name: 'Giờ ngủ ngày thường', at: '21:00' })
  })
  it('đã quá giờ ngủ thì không còn "sắp tới"', () => {
    expect(nextLock({ ...s, now: '2026-10-22T21:30:00' }, 'child-an')).toBeNull()
  })
  it('Trò chơi A đang bị chặn trong Giờ học đến 21:00', () => {
    const block = activeAppBlock(s, 'child-an', 'app-game-a')
    expect(block?.until).toBe('21:00')
    expect(block?.reason).toBe('Giờ học: chặn trò chơi từ 19:00 đến 21:00.')
  })
  it('hết Giờ học thì dùng lại được', () => {
    expect(activeAppBlock({ ...s, now: '2026-10-22T21:30:00' }, 'child-an', 'app-game-a')).toBeNull()
  })
  it('ứng dụng chặn hẳn thì không có hạn', () => {
    expect(activeAppBlock(s, 'child-an', 'app-game-b')).toEqual({ reason: 'Bố mẹ đã chặn ứng dụng này.', until: null })
  })
  it('được duyệt mở trong 20 phút thì tạm thời không bị chặn, hết hạn thì bị chặn lại', () => {
    const allowed = structuredClone(s)
    allowed.commands.push({
      id: 'cmd-x',
      deviceId: 'device-an-pc',
      kind: 'open-app',
      state: 'applied',
      createdAt: '2026-10-22T20:20:00',
      appliedAt: '2026-10-22T20:20:00',
      appId: 'app-game-a',
      minutes: 20,
    })
    expect(activeAppBlock(allowed, 'child-an', 'app-game-a')).toBeNull()
    expect(activeAppBlock({ ...allowed, now: '2026-10-22T20:45:00' }, 'child-an', 'app-game-a')).not.toBeNull()
  })
  it('dùng hết giới hạn riêng của ứng dụng thì bị chặn đến hết ngày', () => {
    const used = structuredClone(s)
    used.now = '2026-10-22T21:30:00'
    used.usage['child-an']!.at(-1)!.byApp['app-video'] = 30
    expect(activeAppBlock(used, 'child-an', 'app-video')).toMatchObject({ until: '00:00' })
  })
  it('ứng dụng không có trong chính sách thì không bị chặn', () => {
    expect(activeAppBlock(s, 'child-an', 'app-la')).toBeNull()
  })
})

describe('getChildDashboard: một nguồn cho cả phụ huynh và trẻ', () => {
  it('gom đủ số liệu', () => {
    const d = getChildDashboard(createSeed(), 'child-an')
    expect(d).toMatchObject({ used: 135, quota: 240, remaining: 105, lastSyncLabel: '20:29' })
    expect(d.topApps).toHaveLength(4)
    expect(d.last7).toHaveLength(7)
    expect(d.requests.every((r) => r.kind !== 'revoke')).toBe(true)
  })
})
