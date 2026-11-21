import { API_URL } from './config.ts'

/** Lỗi trả về từ máy chủ (hoặc không gọi được máy chủ: status 0). `message` luôn là câu tiếng Việt đọc được. */
export class ApiError extends Error {
  readonly status: number
  constructor(status: number, message: string) {
    super(message)
    this.name = 'ApiError'
    this.status = status
  }
}

const NETWORK_MESSAGE = 'Không kết nối được máy chủ. Kiểm tra mạng rồi thử lại.'
const INVALID_MESSAGE = 'Dữ liệu chưa hợp lệ. Kiểm tra lại các ô đã nhập.'

type Detail = string | Array<{ msg?: unknown }> | undefined

/**
 * FastAPI trả lỗi dạng {"detail": "..."} (lỗi nghiệp vụ, tiếng Việt) hoặc {"detail": [{msg, loc}]} (kiểm tra dữ liệu, 422).
 * Câu nghiệp vụ của ta được giữ nguyên; câu mặc định của thư viện (tiếng Anh) thì thay bằng câu chung dễ hiểu.
 */
export function messageFromDetail(status: number, detail: Detail): string {
  if (typeof detail === 'string') return detail
  if (Array.isArray(detail)) {
    const custom = detail
      .map((d) => (typeof d.msg === 'string' ? d.msg.replace(/^Value error, /, '') : ''))
      .find((m) => /[À-ỹ]/.test(m)) // có dấu tiếng Việt: là câu do ta viết
    return custom ?? INVALID_MESSAGE
  }
  if (status === 429) return 'Bạn thao tác quá nhanh. Hãy thử lại sau một lát.'
  if (status >= 500) return 'Máy chủ đang gặp sự cố. Hãy thử lại sau.'
  return 'Không thực hiện được. Hãy thử lại.'
}

type Options = { body?: unknown; token?: string | null; signal?: AbortSignal }

/** Token làm mới của máy trẻ bắt đầu bằng "ogk_" (token truy cập 15 phút: "ogka_"; token phụ huynh là JWT, không có tiền tố). */
const REFRESH_PREFIX = 'ogk_'
/** Xin token truy cập mới khi cái đang có còn dưới chừng này mili giây. */
const REFRESH_MARGIN_MS = 60_000

type Access = { token: string; until: number }
/** Token truy cập theo token làm mới. Chỉ ở trong bộ nhớ: tải lại trang là xin lại (đề F5.4: không lưu token ngắn hạn). */
const accessCache = new Map<string, Promise<Access>>()

function requestAccess(refresh: string): Promise<Access> {
  const pending = send<{ accessToken: string; expiresIn: number }>('POST', '/enroll/refresh', { body: { refreshToken: refresh } }).then(
    (reply) => ({ token: reply.accessToken, until: performance.now() + reply.expiresIn * 1000 }),
  )
  accessCache.set(refresh, pending)
  pending.catch(() => {
    if (accessCache.get(refresh) === pending) accessCache.delete(refresh)
  })
  return pending
}

/** Token truy cập còn hạn cho máy có token làm mới `refresh` (cặp token, đề F5.4). `renew`: bỏ token đang có, xin cái mới. */
export async function deviceAccessToken(refresh: string, renew = false): Promise<string> {
  const cached = renew ? undefined : await accessCache.get(refresh)?.catch(() => undefined)
  if (cached && performance.now() < cached.until - REFRESH_MARGIN_MS) return cached.token
  return (await requestAccess(refresh)).token
}

/**
 * Gọi API: gửi/nhận JSON, gắn token (Bearer) nếu có, và đổi mọi lỗi thành ApiError. 204 trả về undefined.
 * Token làm mới của máy trẻ được tự đổi lấy token truy cập; máy chủ báo 401 thì xin token mới và gửi lại đúng một lần.
 */
export async function api<T>(method: string, path: string, options: Options = {}): Promise<T> {
  const refresh = options.token
  if (!refresh?.startsWith(REFRESH_PREFIX)) return send<T>(method, path, options)
  try {
    return await send<T>(method, path, { ...options, token: await deviceAccessToken(refresh) })
  } catch (error) {
    if (!(error instanceof ApiError) || error.status !== 401 || path === '/enroll/refresh') throw error
    return send<T>(method, path, { ...options, token: await deviceAccessToken(refresh, true) })
  }
}

async function send<T>(method: string, path: string, options: Options = {}): Promise<T> {
  const headers: Record<string, string> = {}
  if (options.token) headers['Authorization'] = `Bearer ${options.token}`
  if (options.body !== undefined) headers['Content-Type'] = 'application/json'

  let response: Response
  try {
    response = await fetch(`${API_URL}${path}`, {
      method,
      headers,
      body: options.body === undefined ? undefined : JSON.stringify(options.body),
      signal: options.signal,
    })
  } catch (error) {
    if (error instanceof DOMException && error.name === 'AbortError') throw error
    throw new ApiError(0, NETWORK_MESSAGE)
  }

  if (response.status === 204) return undefined as T
  let payload: unknown = null
  try {
    payload = await response.json()
  } catch {
    // thân phản hồi không phải JSON: dùng câu mặc định bên dưới
  }
  if (!response.ok) {
    const detail = (payload as { detail?: Detail } | null)?.detail
    throw new ApiError(response.status, messageFromDetail(response.status, detail))
  }
  return payload as T
}
