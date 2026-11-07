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

/** Gọi API: gửi/nhận JSON, gắn token (Bearer) nếu có, và đổi mọi lỗi thành ApiError. 204 trả về undefined. */
export async function api<T>(method: string, path: string, options: Options = {}): Promise<T> {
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
