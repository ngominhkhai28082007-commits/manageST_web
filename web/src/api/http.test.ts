import { afterEach, describe, expect, it, vi } from 'vitest'
import { totpStepOf } from '../auth/authApi.ts'
import { ApiError, api, deviceAccessToken } from './http.ts'
import { PARENT_SESSION } from './session.ts'

type Call = { path: string; auth: string | null }

/** Máy chủ giả: /enroll/refresh cấp "ogka_1", "ogka_2"...; đường khác trả {} hoặc 401 nếu token nằm trong `reject`. */
function fakeServer(reject: string[] = []) {
  const calls: Call[] = []
  let issued = 0
  vi.stubGlobal('fetch', async (url: string, init: RequestInit) => {
    const path = new URL(url, 'http://x').pathname
    const auth = (init.headers as Record<string, string>)['Authorization'] ?? null
    calls.push({ path, auth })
    if (path === '/enroll/refresh') {
      issued += 1
      return new Response(JSON.stringify({ accessToken: `ogka_${issued}`, expiresIn: 900 }), { status: 200 })
    }
    if (auth && reject.includes(auth)) return new Response(JSON.stringify({ detail: 'Token truy cập đã hết hạn.' }), { status: 401 })
    return new Response('{}', { status: 200 })
  })
  return calls
}

afterEach(() => {
  vi.unstubAllGlobals()
})

describe('cặp token của máy trẻ (đề F5.4)', () => {
  it('token làm mới được đổi lấy token truy cập, và một token truy cập dùng cho nhiều lệnh gọi', async () => {
    const calls = fakeServer()
    await api('POST', '/events/heartbeat', { token: 'ogk_mot', body: {} })
    await api('POST', '/events/heartbeat', { token: 'ogk_mot', body: {} })
    expect(calls).toEqual([
      { path: '/enroll/refresh', auth: null },
      { path: '/events/heartbeat', auth: 'Bearer ogka_1' },
      { path: '/events/heartbeat', auth: 'Bearer ogka_1' },
    ])
  })

  it('máy chủ từ chối token truy cập thì xin cái mới và gửi lại đúng một lần', async () => {
    const calls = fakeServer(['Bearer ogka_1'])
    await api('GET', '/sync/device', { token: 'ogk_hai' })
    expect(calls.map((c) => c.auth ?? c.path)).toEqual(['/enroll/refresh', 'Bearer ogka_1', '/enroll/refresh', 'Bearer ogka_2'])
  })

  it('token của phụ huynh đi thẳng, không qua bước đổi token', async () => {
    const calls = fakeServer()
    await api('GET', '/sync/parent', { token: 'eyJhbGciOi.jwt.phu-huynh' })
    expect(calls).toEqual([{ path: '/sync/parent', auth: 'Bearer eyJhbGciOi.jwt.phu-huynh' }])
  })

  it('kênh chuông lấy được token truy cập còn hạn', async () => {
    fakeServer()
    const first = await deviceAccessToken('ogk_ba')
    expect(first).toMatch(/^ogka_/)
    expect(await deviceAccessToken('ogk_ba')).toBe(first)
    expect(await deviceAccessToken('ogk_ba', true)).not.toBe(first)
  })
})

describe('phiên phụ huynh bằng cookie (đề F5.2)', () => {
  it('không gửi token nào, luôn kèm cookie, và thao tác ghi mang mã chống CSRF', async () => {
    const seen: { auth: string | null; csrf: string | null; credentials: RequestCredentials | undefined; method: string }[] = []
    vi.stubGlobal('document', { cookie: 'gio=1; ogk_csrf=ma-chong-csrf' })
    vi.stubGlobal('fetch', async (_url: string, init: RequestInit) => {
      const headers = init.headers as Record<string, string>
      seen.push({ auth: headers['Authorization'] ?? null, csrf: headers['X-CSRF-Token'] ?? null, credentials: init.credentials, method: init.method! })
      return new Response('{}', { status: 200 })
    })
    await api('GET', '/sync/parent', { token: PARENT_SESSION })
    await api('POST', '/requests/r1/approve', { token: PARENT_SESSION, body: {} })
    expect(seen).toEqual([
      { auth: null, csrf: null, credentials: 'include', method: 'GET' },
      { auth: null, csrf: 'ma-chong-csrf', credentials: 'include', method: 'POST' },
    ])
  })
})

describe('lỗi có mã cho máy đọc (xác thực hai bước, đề F5.1)', () => {
  it('máy chủ đòi mã TOTP: web biết đó là bước nhập mã, và vẫn có câu tiếng Việt để hiện', async () => {
    const detail = { code: 'totp_required', message: 'Nhập mã 6 số trong ứng dụng xác thực trên điện thoại.' }
    vi.stubGlobal('fetch', async () => new Response(JSON.stringify({ detail }), { status: 401 }))
    const error = await api('POST', '/auth/login', { body: { id: 'an.me', password: 'x' } }).catch((e: unknown) => e)
    expect(error).toBeInstanceOf(ApiError)
    expect(totpStepOf(error)).toBe('required')
    expect((error as ApiError).message).toBe(detail.message)
  })

  it('lỗi thường không bị hiểu nhầm là bước nhập mã', async () => {
    vi.stubGlobal('fetch', async () => new Response(JSON.stringify({ detail: 'Thông tin đăng nhập không đúng.' }), { status: 401 }))
    const error = await api('POST', '/auth/login', { body: {} }).catch((e: unknown) => e)
    expect(totpStepOf(error)).toBeUndefined()
    expect((error as ApiError).code).toBeUndefined()
  })
})
