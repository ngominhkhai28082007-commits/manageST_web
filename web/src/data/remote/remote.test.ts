import { describe, expect, it } from 'vitest'
import { messageFromDetail } from '../../api/http.ts'
import { createSeed } from '../seed.ts'
import { deviceCall, parentCall, policyBody } from './calls.ts'
import { emptyState, pickChild, shareStructure } from './snapshot.ts'

const state = createSeed()

describe('shareStructure', () => {
  it('giữ nguyên địa chỉ của nhánh không đổi, chỉ nhánh đổi là bản mới', () => {
    const prev = { a: { x: 1, list: [1, 2] }, b: { y: 2 } }
    const next = { a: { x: 1, list: [1, 2] }, b: { y: 3 } }
    const merged = shareStructure(prev, next)
    expect(merged.a).toBe(prev.a)
    expect(merged.b).not.toBe(prev.b)
    expect(merged).toEqual(next)
  })

  it('cả cây giống hệt thì trả về đúng cây cũ', () => {
    const prev = { a: [{ id: 1 }, { id: 2 }] }
    expect(shareStructure(prev, structuredClone(prev))).toBe(prev)
  })

  it('mảng đổi độ dài thì là mảng mới nhưng phần tử cũ vẫn được giữ', () => {
    const first = { id: 1 }
    const prev = [first]
    const merged = shareStructure(prev, [{ id: 1 }, { id: 2 }])
    expect(merged).toHaveLength(2)
    expect(merged[0]).toBe(first)
  })
})

describe('pickChild', () => {
  it('giữ lựa chọn nếu trẻ còn, không thì lấy trẻ đầu tiên, không có trẻ nào thì rỗng', () => {
    const s = { children: [{ id: 'a', name: 'A', birthYear: 2015 }, { id: 'b', name: 'B', birthYear: 2016 }] }
    expect(pickChild(s, 'b')).toBe('b')
    expect(pickChild(s, 'đã-xóa')).toBe('a')
    expect(pickChild(emptyState(), 'a')).toBe('')
  })
})

describe('messageFromDetail', () => {
  it('giữ nguyên câu nghiệp vụ bằng tiếng Việt', () => {
    expect(messageFromDetail(409, 'Tên đăng nhập đã được dùng.')).toBe('Tên đăng nhập đã được dùng.')
  })

  it('lấy câu tiếng Việt do máy chủ viết trong lỗi kiểm tra dữ liệu, bỏ tiền tố của thư viện', () => {
    expect(messageFromDetail(422, [{ msg: 'Value error, Số điện thoại không hợp lệ.' }])).toBe('Số điện thoại không hợp lệ.')
  })

  it('câu tiếng Anh mặc định của thư viện được thay bằng câu chung dễ hiểu', () => {
    expect(messageFromDetail(422, [{ msg: 'String should have at least 8 characters' }])).toMatch(/chưa hợp lệ/)
  })

  it('không có chi tiết thì nói theo mã trạng thái', () => {
    expect(messageFromDetail(429, undefined)).toMatch(/quá nhanh/)
    expect(messageFromDetail(500, undefined)).toMatch(/sự cố/)
  })
})

describe('parentCall', () => {
  const pending = state.requests.find((r) => r.status === 'pending')

  it('lưu chính sách: không gửi bonusToday (máy chủ tự tính và từ chối trường lạ)', () => {
    const policy = state.policies[state.children[0]!.id]!
    const call = parentCall({ type: 'savePolicy', childId: 'chd_1', policy }, state)
    expect(call?.method).toBe('PUT')
    expect(call?.path).toBe('/policy/chd_1')
    expect(call?.body).not.toHaveProperty('bonusToday')
    expect(policyBody(policy)).toHaveProperty('dailyQuota')
  })

  it('duyệt yêu cầu xin giờ gửi số phút; duyệt yêu cầu mở trang web thì KHÔNG gửi số phút', () => {
    expect(pending).toBeDefined()
    const time = { ...state, requests: [{ ...pending!, kind: 'time' as const }] }
    const site = { ...state, requests: [{ ...pending!, kind: 'site' as const }] }
    const action = { type: 'approveRequest' as const, requestId: pending!.id, minutes: 30 }
    expect(parentCall(action, time)?.body).toEqual({ minutes: 30 })
    expect(parentCall(action, site)?.body).toEqual({})
  })

  it('mở báo cáo hay nhật ký là gọi đúng endpoint có ghi dấu vết', () => {
    expect(parentCall({ type: 'logView', childId: 'c', what: 'Báo cáo', range: 30 }, state)?.path).toBe('/reports/c?range=30')
    expect(parentCall({ type: 'logView', childId: 'c', what: 'Báo cáo' }, state)?.path).toBe('/reports/c?range=7')
    expect(parentCall({ type: 'logView', childId: 'c', what: 'Nhật ký truy cập' }, state)?.path).toBe('/audit?childId=c&pageSize=1')
  })

  it('tạo mã ghép nối luôn kèm xác nhận đồng ý của phụ huynh', () => {
    const call = parentCall({ type: 'startPairing', childName: 'Na', birthYear: 2016, deviceName: 'Máy Na', os: 'Windows 11' }, state)
    expect(call).toMatchObject({ method: 'POST', path: '/enroll/start', body: { parentAgrees: true, childName: 'Na' } })
    expect(call?.body).not.toHaveProperty('childId')
  })

  it('hành động chỉ đổi giao diện hoặc của máy trẻ thì không có lệnh gọi', () => {
    expect(parentCall({ type: 'selectChild', childId: 'c' }, state)).toBeNull()
    expect(parentCall({ type: 'uninstallApp', deviceId: 'd' }, state)).toBeNull()
  })

  it('khóa ngay và mở khóa gọi đúng endpoint của thiết bị', () => {
    expect(parentCall({ type: 'lockDevice', deviceId: 'dev_1' }, state)).toEqual({ method: 'POST', path: '/devices/dev_1/lock' })
    expect(parentCall({ type: 'unlockDevice', deviceId: 'dev_1' }, state)).toEqual({ method: 'POST', path: '/devices/dev_1/unlock' })
  })

  it('mã ký tự đặc biệt trong id được mã hóa trong đường dẫn', () => {
    expect(parentCall({ type: 'rejectRequest', requestId: 'a/b c' }, state)?.path).toBe('/requests/a%2Fb%20c/reject')
  })
})

describe('deviceCall', () => {
  const device = state.devices[0]!

  it('xin thêm giờ, xin mở ứng dụng, xin mở trang web, thu hồi đồng thuận', () => {
    expect(deviceCall({ type: 'sendTimeRequest', deviceId: device.id, minutes: 30, reason: 'Làm bài' }, state)?.body).toEqual({
      kind: 'time',
      minutes: 30,
      reason: 'Làm bài',
    })
    expect(deviceCall({ type: 'sendSiteRequest', deviceId: device.id, domain: 'a.example' }, state)?.body).toEqual({ kind: 'site', domain: 'a.example' })
    expect(deviceCall({ type: 'sendRevokeRequest', deviceId: device.id, note: 'Con muốn gỡ' }, state)?.body).toEqual({ kind: 'revoke', note: 'Con muốn gỡ' })
  })

  it('trẻ tự gỡ app: gọi đúng endpoint của chính máy', () => {
    expect(deviceCall({ type: 'uninstallApp', deviceId: device.id }, state)).toEqual({ method: 'POST', path: '/devices/self/uninstall' })
  })

  it('Công cụ demo giả vai agent: gửi sự kiện sử dụng với mã sự kiện riêng mỗi lần (chống đếm trùng)', () => {
    const a = deviceCall({ type: 'demoAddUsage', deviceId: device.id, minutes: 15 }, state)
    const b = deviceCall({ type: 'demoAddUsage', deviceId: device.id, minutes: 15 }, state)
    const idOf = (call: ReturnType<typeof deviceCall>): string => {
      const body = call?.body as { events: Array<{ clientEventId: string }> } | undefined
      return body?.events[0]?.clientEventId ?? ''
    }
    const ids = [idOf(a), idOf(b)]
    expect(a?.path).toBe('/events')
    expect(new Set(ids).size).toBe(2)
  })

  it('hành động của phụ huynh thì không phải việc của máy trẻ', () => {
    expect(deviceCall({ type: 'approveRequest', requestId: 'r', minutes: 5 }, state)).toBeNull()
  })
})
