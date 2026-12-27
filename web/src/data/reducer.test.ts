import { describe, expect, it } from 'vitest'
import { describeParentAction } from '../child/parentActionText.ts'
import type { DayKey } from '../lib/time.ts'
import type { Action } from './actions.ts'
import { nextId, reducer } from './reducer.ts'
import { createSeed } from './seed.ts'
import { getChildDashboard, lockInfo, quotaToday, remainingToday, usedToday } from './selectors.ts'
import type { AppState, Schedule } from './types.ts'
import {
  findAccount,
  isScheduleOverlap,
  validateBirthYear,
  validateGrantMinutes,
  validatePairingCode,
  validatePassword,
  validatePhone,
  validateUsername,
  verifyLogin,
} from './validation.ts'

const run = (s: AppState, ...actions: Action[]): AppState => actions.reduce((acc, a) => reducer(acc, a), s)
const advance = (s: AppState, times = 1): AppState =>
  Array.from({ length: times }).reduce<AppState>((acc) => reducer(acc, { type: 'advanceCommands' }), s)

describe('duyệt yêu cầu và lệnh xuống máy trẻ', () => {
  it('duyệt thì tạo lệnh, ghi nhật ký, và chỉ cộng giờ khi lệnh đã áp dụng', () => {
    let s = reducer(createSeed(), { type: 'approveRequest', requestId: 'req-1', minutes: 15, message: 'Nhớ nghỉ mắt nhé.' })
    expect(s.requests.find((r) => r.id === 'req-1')).toMatchObject({
      status: 'approved',
      grantedMinutes: 15,
      parentMessage: 'Nhớ nghỉ mắt nhé.',
    })
    expect(s.commands.at(-1)).toMatchObject({ kind: 'grant-time', state: 'sent', minutes: 15 })
    expect(s.audit.at(-1)).toMatchObject({ actor: 'parent', action: 'Duyệt yêu cầu' })
    expect(remainingToday(s, 'child-an')).toBe(105)
    s = advance(s, 2)
    expect(s.commands.at(-1)!.state).toBe('applied')
    expect(remainingToday(s, 'child-an')).toBe(120)
  })

  it('máy offline thì lệnh đứng ở "Đã gửi", online lại mới chạy tiếp', () => {
    let s = run(createSeed(), { type: 'setDeviceOnline', deviceId: 'device-an-pc', online: false })
    s = run(s, { type: 'addBonusTime', childId: 'child-an', minutes: 30 })
    s = advance(s)
    expect(s.commands.at(-1)!.state).toBe('sent')
    expect(quotaToday(s, 'child-an')).toBe(240)
    s = run(s, { type: 'setDeviceOnline', deviceId: 'device-an-pc', online: true })
    s = advance(s, 2)
    expect(s.commands.at(-1)!.state).toBe('applied')
    expect(quotaToday(s, 'child-an')).toBe(270)
  })

  it('advanceCommands không đổi gì thì trả đúng state cũ (để không vẽ lại vô ích)', () => {
    const s = createSeed()
    expect(reducer(s, { type: 'advanceCommands' })).toBe(s)
  })

  it('hủy lệnh chỉ được khi chưa tới máy trẻ; lệnh thất bại thì gửi lại được', () => {
    let s = run(createSeed(), { type: 'addBonusTime', childId: 'child-an', minutes: 15 })
    const id = s.commands.at(-1)!.id
    const received = advance(s)
    expect(reducer(received, { type: 'cancelCommand', commandId: id })).toBe(received)
    s = reducer(s, { type: 'cancelCommand', commandId: id })
    expect(s.commands.at(-1)!.state).toBe('cancelled')
    expect(reducer(createSeed(), { type: 'retryCommand', commandId: 'cmd-3' }).commands.find((c) => c.id === 'cmd-3')!.state).toBe('sent')
    expect(reducer(createSeed(), { type: 'retryCommand', commandId: 'cmd-1' })).toEqual(createSeed())
  })

  it('từ chối và hủy yêu cầu', () => {
    const s = run(createSeed(), { type: 'rejectRequest', requestId: 'req-2', message: 'Mai nhé.' })
    expect(s.requests.find((r) => r.id === 'req-2')).toMatchObject({ status: 'rejected', parentMessage: 'Mai nhé.' })
    const again = reducer(s, { type: 'rejectRequest', requestId: 'req-2' })
    expect(again).toBe(s)
    const c = run(createSeed(), { type: 'cancelRequest', requestId: 'req-1' })
    expect(c.requests.find((r) => r.id === 'req-1')!.status).toBe('cancelled')
  })

  it('duyệt yêu cầu mở ứng dụng thì ứng dụng tạm thời dùng được', () => {
    const s = advance(run(createSeed(), { type: 'approveRequest', requestId: 'req-app', minutes: 15 }), 2)
    expect(s.commands.at(-1)).toMatchObject({ kind: 'open-app', appId: 'app-game-a', state: 'applied', minutes: 15 })
  })

  it('duyệt yêu cầu mở trang web thì tên miền được bỏ khỏi danh sách chặn', () => {
    const base = run(createSeed(), { type: 'sendSiteRequest', deviceId: 'device-an-pc', domain: 'Game-Online.example' })
    const req = base.requests.at(-1)!
    expect(req).toMatchObject({ kind: 'site', domain: 'game-online.example' })
    const s = advance(reducer(base, { type: 'approveRequest', requestId: req.id, minutes: 0 }), 2)
    expect(s.policies['child-an']!.domains).not.toContain('game-online.example')
  })
})

describe('kiểm tra đầu vào, không làm gì khi không hợp lệ', () => {
  const seed = createSeed()
  it('đang có yêu cầu chờ thì trẻ không gửi thêm được', () => {
    expect(reducer(seed, { type: 'sendTimeRequest', deviceId: 'device-an-pc', minutes: 15, reason: 'Khác' })).toBe(seed)
  })
  it('hủy yêu cầu cũ rồi mới gửi được yêu cầu mới', () => {
    let s = run(seed, { type: 'cancelRequest', requestId: 'req-1' }, { type: 'cancelRequest', requestId: 'req-2' })
    s = reducer(s, { type: 'sendTimeRequest', deviceId: 'device-an-pc', minutes: 45, reason: 'Làm bài tập', note: 'Còn một bài' })
    expect(s.requests.at(-1)).toMatchObject({ id: 'req-3', status: 'pending', note: 'Còn một bài' })
  })
  it('số phút không hợp lệ thì bị từ chối', () => {
    for (const minutes of [0, -5, 15.5, 241, Number.NaN]) {
      expect(reducer(seed, { type: 'approveRequest', requestId: 'req-1', minutes })).toBe(seed)
      expect(reducer(seed, { type: 'addBonusTime', childId: 'child-an', minutes })).toBe(seed)
    }
  })
  it('máy đã thu hồi thì mọi thao tác bị bỏ qua', () => {
    const rev = { ...seed, devices: seed.devices.map((d) => (d.id === 'device-an-pc' ? { ...d, status: 'revoked' as const } : d)) }
    expect(reducer(rev, { type: 'demoAddUsage', deviceId: 'device-an-pc', minutes: 15 })).toBe(rev)
    expect(reducer(rev, { type: 'addBonusTime', childId: 'child-an', minutes: 15 })).toBe(rev)
    expect(reducer(rev, { type: 'sendTimeRequest', deviceId: 'device-an-pc', minutes: 15, reason: 'Khác' })).toBe(rev)
  })
  it('id không tồn tại thì không làm gì', () => {
    expect(reducer(seed, { type: 'approveRequest', requestId: 'nope', minutes: 15 })).toBe(seed)
    expect(reducer(seed, { type: 'confirmRevoke', requestId: 'req-1' })).toBe(seed)
    expect(reducer(seed, { type: 'selectChild', childId: 'nope' })).toBe(seed)
    expect(reducer(seed, { type: 'deleteChildData', childId: 'nope' })).toBe(seed)
  })
})

describe('thu hồi đồng thuận và gỡ app', () => {
  it('xác nhận thu hồi thì máy ngừng ghi ngay, yêu cầu khác của máy đó bị hủy', () => {
    const r = reducer(createSeed(), { type: 'confirmRevoke', requestId: 'req-revoke' })
    expect(r.devices.find((d) => d.id === 'device-an-pc')!.status).toBe('revoked')
    expect(r.requests.find((q) => q.id === 'req-revoke')!.status).toBe('confirmed')
    expect(r.requests.filter((q) => q.deviceId === 'device-an-pc' && q.status === 'pending')).toHaveLength(0)
    expect(r.audit.at(-1)).toMatchObject({ actor: 'parent', action: 'Xác nhận thu hồi' })
  })
  it('không có đường từ chối yêu cầu thu hồi', () => {
    const s = createSeed()
    expect(reducer(s, { type: 'rejectRequest', requestId: 'req-revoke' })).toBe(s)
    expect(reducer(s, { type: 'approveRequest', requestId: 'req-revoke', minutes: 15 })).toBe(s)
  })
  it('trẻ gửi yêu cầu thu hồi: chỉ một yêu cầu đang chờ cho mỗi máy', () => {
    const s = createSeed()
    expect(reducer(s, { type: 'sendRevokeRequest', deviceId: 'device-an-pc' })).toBe(s)
    const cancelled = run(s, { type: 'cancelRequest', requestId: 'req-revoke' })
    expect(reducer(cancelled, { type: 'sendRevokeRequest', deviceId: 'device-an-pc', note: 'Con muốn tự quản lý.' }).requests.at(-1)).toMatchObject({ kind: 'revoke', status: 'pending' })
  })
  it('trẻ gỡ app: yêu cầu đang chờ và lệnh đang đi bị hủy, ghi nhật ký', () => {
    const s = run(createSeed(), { type: 'addBonusTime', childId: 'child-an', minutes: 15 }, { type: 'uninstallApp', deviceId: 'device-an-pc' })
    expect(s.devices.find((d) => d.id === 'device-an-pc')!.status).toBe('uninstalled')
    expect(s.requests.filter((r) => r.status === 'pending')).toHaveLength(0)
    expect(s.commands.at(-1)!.state).toBe('cancelled')
    expect(s.audit.at(-1)).toMatchObject({ actor: 'child', action: 'Gỡ app' })
    expect(reducer(s, { type: 'uninstallApp', deviceId: 'device-an-pc' })).toBe(s)
  })
  it('phụ huynh gỡ ngay trên máy trẻ: máy dừng như khi trẻ tự gỡ, nhưng nhật ký ghi là việc của phụ huynh', () => {
    const s = run(createSeed(), { type: 'uninstallByParent', deviceId: 'device-an-pc' })
    expect(s.devices.find((d) => d.id === 'device-an-pc')!.status).toBe('uninstalled')
    expect(s.requests.filter((r) => r.status === 'pending')).toHaveLength(0)
    expect(s.audit.at(-1)).toMatchObject({ actor: 'parent', action: 'Gỡ app bằng mật khẩu phụ huynh' })
    expect(describeParentAction(s.audit.at(-1)!).text).toBe('Bố mẹ gỡ app trên máy của bạn bằng mật khẩu')
    expect(reducer(s, { type: 'uninstallByParent', deviceId: 'device-an-pc' })).toBe(s)
  })
  it('xóa khỏi danh sách chỉ áp dụng cho máy không còn hoạt động', () => {
    const s = createSeed()
    expect(reducer(s, { type: 'removeDevice', deviceId: 'device-an-pc' })).toBe(s)
    const r = reducer(s, { type: 'removeDevice', deviceId: 'device-an-laptop' })
    expect(r.devices.map((d) => d.id)).toEqual(['device-an-pc', 'device-minh-pc'])
  })
})

describe('phụ huynh thu hồi hoặc gỡ thiết bị', () => {
  it('thu hồi: máy ngừng ghi ngay, yêu cầu đang chờ bị hủy, ghi nhật ký cho trẻ thấy', () => {
    const r = reducer(createSeed(), { type: 'revokeDevice', deviceId: 'device-an-pc' })
    expect(r.devices.find((d) => d.id === 'device-an-pc')?.status).toBe('revoked')
    expect(r.requests.filter((x) => x.deviceId === 'device-an-pc' && x.status === 'pending')).toEqual([])
    expect(r.commands.at(-1)).toMatchObject({ kind: 'revoke', state: 'applied' })
    expect(r.audit.at(-1)).toMatchObject({ actor: 'parent', action: 'Thu hồi đồng thuận' })
    // máy đã thu hồi thì mọi thao tác sau đó bị bỏ qua
    expect(reducer(r, { type: 'revokeDevice', deviceId: 'device-an-pc' })).toBe(r)
    expect(reducer(r, { type: 'demoAddUsage', deviceId: 'device-an-pc', minutes: 15 })).toBe(r)
  })

  it('gỡ thiết bị: biến khỏi danh sách, hủy lệnh đang đi, dọn mã ghép nối của máy đó', () => {
    const s = createSeed()
    const r = reducer(s, { type: 'unlinkDevice', deviceId: 'device-minh-pc' })
    expect(r.devices.some((d) => d.id === 'device-minh-pc')).toBe(false)
    expect(r.pairing).toBeUndefined()
    expect(r.audit.at(-1)).toMatchObject({ actor: 'parent', action: 'Gỡ thiết bị' })
    expect(reducer(r, { type: 'unlinkDevice', deviceId: 'device-minh-pc' })).toBe(r)
  })
})

describe('sửa thông tin trẻ', () => {
  it('đổi tên và năm sinh, ghi nhật ký để trẻ thấy', () => {
    const r = reducer(createSeed(), { type: 'updateChild', childId: 'child-an', name: '  An Nhiên ', birthYear: 2014 })
    expect(r.children.find((c) => c.id === 'child-an')).toEqual({ id: 'child-an', name: 'An Nhiên', birthYear: 2014 })
    expect(r.audit.at(-1)).toMatchObject({ actor: 'parent', childId: 'child-an', action: 'Sửa thông tin trẻ' })
  })

  it('tên trống, năm sinh sai, trẻ không tồn tại hoặc không đổi gì thì không làm gì', () => {
    const s = createSeed()
    expect(reducer(s, { type: 'updateChild', childId: 'child-an', name: '   ', birthYear: 2015 })).toBe(s)
    expect(reducer(s, { type: 'updateChild', childId: 'child-an', name: 'Bé An', birthYear: 1990 })).toBe(s)
    expect(reducer(s, { type: 'updateChild', childId: 'child-an', name: 'Bé An', birthYear: 2099 })).toBe(s)
    expect(reducer(s, { type: 'updateChild', childId: 'nope', name: 'X', birthYear: 2015 })).toBe(s)
    expect(reducer(s, { type: 'updateChild', childId: 'child-an', name: 'Bé An', birthYear: 2015 })).toBe(s)
  })
})

describe('xóa toàn bộ dữ liệu', () => {
  it('xóa số liệu và yêu cầu, giữ chính sách và nhật ký, ghi nhật ký', () => {
    const seed = createSeed()
    const r = reducer(seed, { type: 'deleteChildData', childId: 'child-an' })
    expect(usedToday(r, 'child-an')).toBe(0)
    expect(r.requests.filter((q) => q.childId === 'child-an')).toHaveLength(0)
    expect(r.policies['child-an']).toEqual(seed.policies['child-an'])
    expect(r.audit.length).toBe(seed.audit.length + 1)
    expect(r.audit.at(-1)).toMatchObject({ action: 'Xóa toàn bộ dữ liệu' })
    expect(r.deletions).toHaveLength(1)
  })
  it('máy trẻ xóa khi nhận lệnh; máy offline thì lệnh xếp hàng chờ', () => {
    let s = run(createSeed(), { type: 'setDeviceOnline', deviceId: 'device-an-pc', online: false }, { type: 'deleteChildData', childId: 'child-an' })
    expect(s.commands.at(-1)).toMatchObject({ kind: 'delete-data', state: 'sent' })
    s = advance(run(s, { type: 'setDeviceOnline', deviceId: 'device-an-pc', online: true }), 2)
    expect(s.commands.at(-1)!.state).toBe('applied')
    expect(s.audit.at(-1)).toMatchObject({ actor: 'system', action: 'Máy trẻ đã xóa dữ liệu' })
  })
  it('giống máy chủ: lệnh tới mọi máy của trẻ, xóa cả nhiệm vụ và giờ thưởng hôm nay', () => {
    const seed = createSeed()
    const pc = seed.devices.find((d) => d.id === 'device-an-pc')!
    const mission = { id: 'mis-1', childId: 'child-an', title: 'Dọn bàn', minutes: 10, status: 'open' as const, createdAt: seed.now }
    const start: AppState = {
      ...seed,
      devices: [...seed.devices, { ...pc, id: 'device-an-2', name: 'Máy thứ hai' }],
      missions: [mission, { ...mission, id: 'mis-2', childId: 'child-minh' }],
      policies: { ...seed.policies, 'child-an': { ...seed.policies['child-an']!, bonusToday: 30 } },
    }
    const r = reducer(start, { type: 'deleteChildData', childId: 'child-an' })
    const sent = r.commands.slice(start.commands.length)
    expect(sent.map((c) => [c.deviceId, c.kind])).toEqual([
      ['device-an-pc', 'delete-data'],
      ['device-an-2', 'delete-data'],
    ])
    expect(new Set(r.commands.map((c) => c.id)).size).toBe(r.commands.length)
    expect(r.deletions.at(-1)!.commandId).toBe(sent[0]!.id)
    expect(r.missions!.map((m) => m.id)).toEqual(['mis-2'])
    expect(r.policies['child-an']!.bonusToday).toBe(0)
  })
  it('trẻ chưa có máy hoạt động thì vẫn xóa được phía máy chủ, không tạo lệnh', () => {
    const seed = createSeed()
    const r = reducer(seed, { type: 'deleteChildData', childId: 'child-minh' })
    expect(r.commands).toHaveLength(seed.commands.length)
    expect(r.deletions).toHaveLength(1)
  })
})

describe('chính sách', () => {
  it('đổi quota ghi nhật ký từng ngày, bonusToday không bị phụ huynh sửa trực tiếp', () => {
    const seed = createSeed()
    const policy = structuredClone(seed.policies['child-an']!)
    policy.dailyQuota.T7 = 360
    policy.bonusToday = 999
    const r = reducer(seed, { type: 'savePolicy', childId: 'child-an', policy })
    expect(r.policies['child-an']!.bonusToday).toBe(0)
    expect(r.audit.find((e) => e.action === 'Đổi quota' && e.at === seed.now)).toMatchObject({ detail: 'T7: 5 giờ → 6 giờ' })
    expect(r.commands.at(-1)).toMatchObject({ kind: 'policy', state: 'sent' })
  })
  it('lưu y hệt chính sách cũ thì không đổi gì', () => {
    const seed = createSeed()
    expect(reducer(seed, { type: 'savePolicy', childId: 'child-an', policy: structuredClone(seed.policies['child-an']!) })).toBe(seed)
  })
})

describe('ghi nhật ký xem', () => {
  it('xem báo cáo ghi một dòng; xem lặp lại trong 1 phút không ghi thêm', () => {
    const s = reducer(createSeed(), { type: 'logView', childId: 'child-an', what: 'Báo cáo', range: 30 })
    expect(s.audit.at(-1)).toMatchObject({ action: 'Xem báo cáo', detail: 'Bé An · 30 ngày' })
    expect(reducer(s, { type: 'logView', childId: 'child-an', what: 'Báo cáo', range: 30 })).toBe(s)
    const later = reducer({ ...s, now: '2026-10-22T20:35:00' }, { type: 'logView', childId: 'child-an', what: 'Báo cáo', range: 30 })
    expect(later.audit).toHaveLength(s.audit.length + 1)
  })
})

describe('ghép nối thiết bị', () => {
  const start: Action = { type: 'startPairing', childName: 'Bé Na', birthYear: 2016, deviceName: 'Máy của Na', os: 'Windows 10' }

  it('luồng đầy đủ: phụ huynh tạo mã, máy trẻ nhập mã, trẻ đồng ý', () => {
    let s = reducer(createSeed(), start)
    const pairing = s.pairing!
    expect(pairing).toMatchObject({ state: 'waiting' })
    expect(pairing.code).toMatch(/^[ABCDEFGHJKMNPQRSTVWXYZ2-9]{8}$/) // mã 8 ký tự (đề mục 4.3 P1)
    const dev = s.devices.find((d) => d.id === pairing.deviceId)!
    expect(dev).toMatchObject({ status: 'pending', name: 'Máy của Na' })
    expect(s.children.at(-1)).toMatchObject({ name: 'Bé Na', birthYear: 2016 })
    expect(s.policies[pairing.childId]).toBeDefined()

    s = reducer(s, { type: 'enterPairingCode', code: pairing.code.replace(/(\d{3})(\d{3})/, '$1 $2') })
    expect(s.pairing!.state).toBe('code-entered')
    s = reducer(s, { type: 'childConsent', agree: true })
    expect(s.pairing!.state).toBe('child-agreed')
    expect(s.devices.find((d) => d.id === dev.id)).toMatchObject({ status: 'online' })
    expect(s.devices.find((d) => d.id === dev.id)!.consent.childAt).toBe(s.now)
    expect(s.audit.at(-1)).toMatchObject({ actor: 'child', action: 'Đồng ý ghép nối' })
  })

  it('sai mã hoặc hết hạn thì báo lỗi, thử lại đúng thì qua', () => {
    let s = reducer(createSeed(), start)
    const code = s.pairing!.code
    const wrong = reducer(s, { type: 'enterPairingCode', code: code === 'AAAA2222' ? 'BBBB3333' : 'AAAA2222' })
    expect(wrong.pairing).toMatchObject({ state: 'waiting', error: 'Mã chưa đúng. Kiểm tra lại 8 ký tự.' })
    const expired = reducer({ ...s, now: '2026-10-22T20:45:00' }, { type: 'enterPairingCode', code })
    expect(expired.pairing).toMatchObject({ state: 'waiting', error: 'Mã đã hết hạn. Nhờ bố mẹ tạo mã mới.' })
    // tạo mã mới thì mã cũ không dùng được nữa
    s = reducer({ ...s, now: '2026-10-22T20:45:00' }, { type: 'regeneratePairingCode' })
    expect(s.pairing!.code).not.toBe(code)
    expect(s.pairing!.error).toBeUndefined()
    expect(reducer(s, { type: 'enterPairingCode', code }).pairing!.error).toBe('Mã chưa đúng. Kiểm tra lại 8 ký tự.')
    expect(reducer(s, { type: 'enterPairingCode', code: s.pairing!.code }).pairing!.state).toBe('code-entered')
  })

  it('trẻ không đồng ý thì máy vẫn chờ, không online', () => {
    let s = reducer(createSeed(), start)
    s = run(s, { type: 'enterPairingCode', code: s.pairing!.code }, { type: 'childConsent', agree: false })
    expect(s.pairing!.state).toBe('child-declined')
    expect(s.devices.at(-1)!.status).toBe('pending')
    expect(s.audit.at(-1)).toMatchObject({ action: 'Không đồng ý ghép nối' })
  })

  it('trẻ chưa nhập mã thì không thể "đồng ý" tắt', () => {
    const s = reducer(createSeed(), start)
    expect(reducer(s, { type: 'childConsent', agree: true })).toBe(s)
  })

  it('hủy ghép nối thì bỏ máy đang chờ', () => {
    const s = run(createSeed(), start, { type: 'cancelPairing' })
    expect(s.pairing).toBeUndefined()
    expect(s.devices.map((d) => d.name)).not.toContain('Máy của Na')
  })

  it('thông tin không hợp lệ thì không tạo gì', () => {
    const s = createSeed()
    expect(reducer(s, { ...start, childName: '  ' } as Action)).toBe(s)
    expect(reducer(s, { ...start, birthYear: 1990 } as Action)).toBe(s)
    expect(reducer(s, { ...start, deviceName: '' } as Action)).toBe(s)
  })

  it('xem mã ghép nối của máy đang chờ (Bé Minh) tạo mã mới cho đúng máy đó', () => {
    const s = reducer(createSeed(), { type: 'regeneratePairingCode', deviceId: 'device-minh-pc' })
    expect(s.pairing).toMatchObject({ deviceId: 'device-minh-pc', childId: 'child-minh', state: 'waiting' })
    expect(s.pairing!.code).not.toBe('483915')
  })
})

describe('công cụ demo', () => {
  it('cộng 15 phút sử dụng và dùng hết quota', () => {
    let s = reducer(createSeed(), { type: 'demoAddUsage', deviceId: 'device-an-pc', minutes: 15 })
    expect(usedToday(s, 'child-an')).toBe(150)
    s = reducer(s, { type: 'demoUseAllQuota', deviceId: 'device-an-pc' })
    expect(usedToday(s, 'child-an')).toBe(240)
    expect(remainingToday(s, 'child-an')).toBe(0)
    expect(reducer(s, { type: 'demoUseAllQuota', deviceId: 'device-an-pc' })).toBe(s)
  })
  it('trẻ mới chưa có dữ liệu vẫn cộng được', () => {
    const s = run(createSeed(), { type: 'setDeviceOnline', deviceId: 'device-minh-pc', online: true })
    expect(s.devices.find((d) => d.id === 'device-minh-pc')!.status).toBe('pending') // chưa ghép nối xong thì không dùng được
    expect(reducer(s, { type: 'demoAddUsage', deviceId: 'device-minh-pc', minutes: 15 })).toBe(s)
  })
  it('nhảy sang giờ khác trong ngày giữ nguyên số phút được cho thêm; sang ngày mới thì mất', () => {
    let s = advance(run(createSeed(), { type: 'addBonusTime', childId: 'child-an', minutes: 30 }), 2)
    expect(quotaToday(s, 'child-an')).toBe(270)
    s = reducer(s, { type: 'demoSetNow', iso: '2026-10-22T20:50:00' })
    expect(quotaToday(s, 'child-an')).toBe(270)
    s = reducer(s, { type: 'demoSetNow', iso: '2026-10-23T08:00:00' })
    expect(quotaToday(s, 'child-an')).toBe(240)
    expect(usedToday(s, 'child-an')).toBe(0)
  })
  it('giờ không hợp lệ thì bỏ qua', () => {
    const s = createSeed()
    expect(reducer(s, { type: 'demoSetNow', iso: 'hôm qua' })).toBe(s)
    expect(reducer(s, { type: 'demoSetNow', iso: s.now })).toBe(s)
  })
  it('reset về dữ liệu mẫu', () => {
    const s = run(createSeed(), { type: 'deleteChildData', childId: 'child-an' }, { type: 'reset' })
    expect(s).toEqual(createSeed())
  })
})

describe('tài khoản', () => {
  it('đăng ký rồi vào luôn; trùng tên hoặc dữ liệu sai thì không tạo', () => {
    const seed = createSeed()
    const s = reducer(seed, { type: 'register', phone: '0987 654 321', username: 'me.na', password: 'matkhau456' })
    expect(s.accounts.at(-1)).toMatchObject({ phone: '0987654321', username: 'me.na' })
    expect(s.sessionUser).toBe('me.na')
    expect(reducer(seed, { type: 'register', phone: '0987654321', username: 'AN.ME', password: 'matkhau456' })).toBe(seed)
    expect(reducer(seed, { type: 'register', phone: '09123', username: 'me.na', password: 'matkhau456' })).toBe(seed)
    expect(reducer(seed, { type: 'register', phone: '0912345678', username: 'me.na2', password: 'matkhau456' })).toBe(seed)
    expect(reducer(seed, { type: 'register', phone: '0987654321', username: '0987654321', password: 'matkhau456' })).toBe(seed)
    expect(reducer(seed, { type: 'register', phone: '0987654321', username: 'me.na', password: 'ngan' })).toBe(seed)
  })
  it('đăng nhập bằng tên hoặc số điện thoại, đăng xuất', () => {
    const seed = createSeed()
    expect(reducer(seed, { type: 'login', username: '0912 345 678' }).sessionUser).toBe('an.me')
    expect(reducer(seed, { type: 'login', username: 'AN.ME' }).sessionUser).toBe('an.me')
    expect(reducer(seed, { type: 'login', username: 'khong-co' })).toBe(seed)
    const out = run(seed, { type: 'login', username: 'an.me' }, { type: 'logout' })
    expect(out.sessionUser).toBeUndefined()
    expect(reducer(out, { type: 'logout' })).toBe(out)
  })
  it('Google: tài khoản mới thì hỏi tạo, đã có thì vào luôn', () => {
    const seed = createSeed()
    expect(reducer(seed, { type: 'googleSignIn', email: 'tenminhhoa@gmail.com', create: false })).toBe(seed)
    const created = reducer(seed, { type: 'googleSignIn', email: 'tenminhhoa@gmail.com', create: true })
    expect(created.sessionUser).toBe('tenminhhoa@gmail.com')
    const again = reducer(run(created, { type: 'logout' }), { type: 'googleSignIn', email: 'TenMinhHoa@gmail.com', create: false })
    expect(again.sessionUser).toBe('tenminhhoa@gmail.com')
    expect(again.accounts).toHaveLength(2)
    expect(reducer(seed, { type: 'googleSignIn', email: 'khong-phai-email', create: true })).toBe(seed)
  })
  it('đặt lại mật khẩu thì đăng xuất các phiên cũ', () => {
    const s = run(createSeed(), { type: 'login', username: 'an.me' }, { type: 'resetPassword', username: '0912345678', password: 'matkhaumoi1' })
    expect(s.sessionUser).toBeUndefined()
    expect(verifyLogin(s.accounts, 'an.me', 'matkhaumoi1')).not.toBeNull()
    expect(verifyLogin(s.accounts, 'an.me', 'matkhau123')).toBeNull()
    expect(reducer(createSeed(), { type: 'resetPassword', username: 'an.me', password: 'ngan' })).toEqual(createSeed())
  })
})

describe('kiểm tra giá trị nhập', () => {
  it('validateGrantMinutes', () => {
    expect(validateGrantMinutes('')).toBe('Nhập số phút.')
    expect(validateGrantMinutes('   ')).toBe('Nhập số phút.')
    expect(validateGrantMinutes('0')).toBe('Số phút phải từ 1 đến 240.')
    expect(validateGrantMinutes('abc')).toBe('Nhập số phút.')
    expect(validateGrantMinutes('-5')).toBe('Nhập số phút.')
    expect(validateGrantMinutes('1.5')).toBe('Nhập số phút.')
    expect(validateGrantMinutes('241')).toBe('Số phút phải từ 1 đến 240.')
    expect(validateGrantMinutes('30')).toBeNull()
    expect(validateGrantMinutes(' 240 ')).toBeNull()
  })
  it('các lỗi đăng ký đúng như wireframe', () => {
    const accounts = createSeed().accounts
    expect(validatePhone('09123')).toBe('Số điện thoại không hợp lệ.')
    expect(validatePhone('0912 345 678')).toBeNull()
    expect(validateUsername('an.me', accounts)).toBe('Tên đăng nhập đã được dùng.')
    expect(validateUsername('0912345678', accounts)).toBe('Tên đăng nhập cần có ít nhất một chữ cái.')
    expect(validateUsername('ab', accounts)).toBe('Tên đăng nhập cần ít nhất 3 ký tự.')
    expect(validateUsername('Mẹ An', accounts)).toContain('chữ không dấu')
    expect(validatePassword('123456789')).toBe('Mật khẩu cần ít nhất 10 ký tự.')
    expect(validatePassword('1234567890')).toBeNull()
    expect(validatePairingCode('ABCD 234')).toBe('Nhập đủ 8 ký tự.')
    expect(validatePairingCode('abcd-2345')).toBeNull() // chữ thường, có gạch: vẫn là một mã
    expect(validatePairingCode('ABCD0123')).toContain('không có 0, O, 1') // ký tự dễ nhầm không có trong mã
    expect(validateBirthYear('20150', 2026)).toBe('Nhập năm sinh gồm 4 chữ số.')
    expect(validateBirthYear('2030', 2026)).toBe('Năm sinh từ 2000 đến 2026.')
    expect(validateBirthYear('2015', 2026)).toBeNull()
    expect(findAccount(accounts, '  ')).toBeUndefined()
  })
  it('isScheduleOverlap, kể cả khung đi qua nửa đêm', () => {
    const sched = (from: string, to: string, days: DayKey[]): Schedule => ({ id: 'x', name: 'x', kind: 'lock', from, to, days })
    expect(isScheduleOverlap(sched('19:00', '21:00', ['T2']), sched('20:00', '22:00', ['T2']))).toBe(true)
    expect(isScheduleOverlap(sched('21:00', '07:00', ['T2']), sched('06:00', '08:00', ['T2']))).toBe(true)
    expect(isScheduleOverlap(sched('19:00', '21:00', ['T2']), sched('21:00', '22:00', ['T2']))).toBe(false)
    expect(isScheduleOverlap(sched('19:00', '21:00', ['T2']), sched('19:00', '21:00', ['T3']))).toBe(false)
    expect(isScheduleOverlap(sched('19:00', '21:00', ['T2', 'T3']), sched('20:00', '21:00', ['T3', 'CN']))).toBe(true)
  })
})

describe('nextId', () => {
  it('tạo id kế tiếp, bỏ qua id không theo số', () => {
    expect(nextId('req', [{ id: 'req-1' }, { id: 'req-app' }, { id: 'req-7' }])).toBe('req-8')
    expect(nextId('child', [{ id: 'child-an' }])).toBe('child-1')
  })
})

describe('lệnh khẩn: khóa ngay, mở khóa (F4.2)', () => {
  it('khóa ngay tạo lệnh và ghi nhật ký; máy chỉ khóa khi đã áp dụng lệnh', () => {
    let s = run(createSeed(), { type: 'lockDevice', deviceId: 'device-an-pc' })
    expect(s.commands.at(-1)).toMatchObject({ kind: 'lock-now', state: 'sent' })
    expect(s.audit.at(-1)).toMatchObject({ actor: 'parent', action: 'Khóa máy ngay', childId: 'child-an' })
    expect(lockInfo(s, 'child-an')?.reason).not.toBe('parent')
    s = advance(s, 2)
    expect(s.devices.find((d) => d.id === 'device-an-pc')?.parentLocked).toBe(true)
    expect(lockInfo(s, 'child-an')).toEqual({ reason: 'parent', unlockAt: null })
  })

  it('mở khóa bỏ lệnh khóa của phụ huynh', () => {
    let s = advance(run(createSeed(), { type: 'lockDevice', deviceId: 'device-an-pc' }), 2)
    s = advance(run(s, { type: 'unlockDevice', deviceId: 'device-an-pc' }), 2)
    expect(s.audit.some((e) => e.action === 'Mở khóa máy')).toBe(true)
    expect(lockInfo(s, 'child-an')?.reason).not.toBe('parent')
  })

  it('máy đã thu hồi thì không khóa được và không còn tính là đang khóa', () => {
    let s = advance(run(createSeed(), { type: 'lockDevice', deviceId: 'device-an-pc' }), 2)
    s = run(s, { type: 'revokeDevice', deviceId: 'device-an-pc' })
    expect(lockInfo(s, 'child-an')?.reason).not.toBe('parent')
    expect(run(s, { type: 'lockDevice', deviceId: 'device-an-pc' })).toBe(s)
  })
})

describe('trẻ có hai máy: lệnh dành cho cả trẻ tới mọi máy (giống máy chủ)', () => {
  const twoDevices = (): AppState => {
    const seed = createSeed()
    const pc = seed.devices.find((d) => d.id === 'device-an-pc')!
    return { ...seed, devices: [...seed.devices, { ...pc, id: 'device-an-2', name: 'Máy thứ hai' }] }
  }
  const newCommands = (before: AppState, after: AppState) => after.commands.slice(before.commands.length).map((c) => [c.deviceId, c.kind])

  it('cộng giờ tới cả hai máy nhưng chỉ cộng một lần', () => {
    const start = twoDevices()
    const s = reducer(start, { type: 'addBonusTime', childId: 'child-an', minutes: 15 })
    expect(newCommands(start, s)).toEqual([
      ['device-an-pc', 'grant-time'],
      ['device-an-2', 'grant-time'],
    ])
    expect(advance(s, 2).policies['child-an']!.bonusToday).toBe(15)
  })
  it('hai lần cộng giờ riêng thì cộng cả hai', () => {
    const s = run(twoDevices(), { type: 'addBonusTime', childId: 'child-an', minutes: 15 }, { type: 'addBonusTime', childId: 'child-an', minutes: 15 })
    expect(advance(s, 2).policies['child-an']!.bonusToday).toBe(30)
  })
  it('thưởng nhiệm vụ tới cả hai máy, cộng một lần', () => {
    let s = run(twoDevices(), { type: 'assignMission', childId: 'child-an', title: 'Dọn bàn', minutes: 10 })
    const id = s.missions!.at(-1)!.id
    const before = run(s, { type: 'missionDone', missionId: id })
    s = reducer(before, { type: 'approveMission', missionId: id })
    expect(newCommands(before, s)).toEqual([
      ['device-an-pc', 'grant-time'],
      ['device-an-2', 'grant-time'],
    ])
    expect(advance(s, 2).policies['child-an']!.bonusToday).toBe(10)
  })
  it('chính sách mới báo cho cả hai máy', () => {
    const start = twoDevices()
    const policy = structuredClone(start.policies['child-an']!)
    policy.reminderMinutes = 5
    const s = reducer(start, { type: 'savePolicy', childId: 'child-an', policy })
    expect(newCommands(start, s)).toEqual([
      ['device-an-pc', 'policy'],
      ['device-an-2', 'policy'],
    ])
  })
  it('lần đồng bộ cuối là của máy mới nhất', () => {
    const start = twoDevices()
    const s = { ...start, devices: start.devices.map((d) => (d.id === 'device-an-2' ? { ...d, lastSeen: start.now } : d)) }
    expect(getChildDashboard(s, 'child-an').lastSyncLabel).toBe(start.now.slice(11, 16))
  })
})
