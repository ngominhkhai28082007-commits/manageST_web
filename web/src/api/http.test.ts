import { afterEach, describe, expect, it, vi } from 'vitest'
import { api, deviceAccessToken } from './http.ts'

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
