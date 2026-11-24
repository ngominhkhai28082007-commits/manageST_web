// Nơi giữ "chìa khóa" của hai bên trong trình duyệt. Mỗi cái một khóa riêng, để cùng một trình duyệt có thể
// vừa là phụ huynh (token đăng nhập) vừa giả lập máy của trẻ (token thiết bị) khi trình bày.

const PARENT_KEY = 'gio-xanh:token'
const DEVICE_KEY = 'gio-xanh:device'
const CHILD_KEY = 'gio-xanh:child'
const FINGERPRINT_KEY = 'gio-xanh:device-fp'

function read(key: string): string | null {
  try {
    return window.localStorage.getItem(key)
  } catch {
    return null // trình duyệt chặn lưu trữ: coi như chưa đăng nhập
  }
}

function write(key: string, value: string | null): void {
  try {
    if (value === null) window.localStorage.removeItem(key)
    else window.localStorage.setItem(key, value)
  } catch {
    // không ghi được thì phiên này chỉ sống đến khi tải lại trang
  }
}

let memoryFingerprint: string | null = null

/**
 * Dấu vân tay của "máy trẻ" giả lập trong trình duyệt (đề mục 4.3 P1): 32 byte ngẫu nhiên, sinh một lần cho trình duyệt này.
 * Agent thật dùng băm của mã máy Windows; trình duyệt không có mã máy nên dùng số ngẫu nhiên, không lấy gì về người dùng.
 */
export function deviceFingerprint(): string {
  const saved = read(FINGERPRINT_KEY) ?? memoryFingerprint
  if (saved && /^[0-9a-f]{64}$/.test(saved)) return saved
  const bytes = crypto.getRandomValues(new Uint8Array(32))
  const fresh = Array.from(bytes, (b) => b.toString(16).padStart(2, '0')).join('')
  memoryFingerprint = fresh
  write(FINGERPRINT_KEY, fresh)
  return fresh
}

export const PARENT_TOKEN_KEY = PARENT_KEY
export const DEVICE_CREDS_KEY = DEVICE_KEY

/**
 * Phụ huynh (đề F5.2): phiên nằm trong cookie HttpOnly do máy chủ đặt, JavaScript không đọc được nên mã độc chèn vào trang không lấy
 * được. Trình duyệt chỉ nhớ một dấu "đang đăng nhập bằng cookie" (không phải bí mật) để biết có cần hỏi lại máy chủ khi mở trang.
 */
export const PARENT_SESSION = 'cookie'

export const parentToken = {
  get: (): string | null => (read(PARENT_KEY) === PARENT_SESSION ? PARENT_SESSION : null),
  set: () => write(PARENT_KEY, PARENT_SESSION),
  clear: () => write(PARENT_KEY, null),
}

/** Mã chống CSRF máy chủ đặt trong cookie `ogk_csrf` (đọc được): gửi lại trong header X-CSRF-Token khi ghi. */
export function csrfToken(): string | null {
  const match = typeof document === 'undefined' ? null : document.cookie.match(/(?:^|;\s*)ogk_csrf=([^;]+)/)
  return match ? decodeURIComponent(match[1]!) : null
}

/** Token thiết bị chỉ được máy chủ trả về MỘT lần lúc trẻ đồng ý, nên phải lưu lại ngay. */
export type DeviceCreds = { token: string; deviceId: string }

export const deviceCreds = {
  get: (): DeviceCreds | null => {
    const raw = read(DEVICE_KEY)
    if (!raw) return null
    try {
      const v = JSON.parse(raw) as Partial<DeviceCreds>
      return typeof v.token === 'string' && typeof v.deviceId === 'string' ? { token: v.token, deviceId: v.deviceId } : null
    } catch {
      return null
    }
  },
  set: (creds: DeviceCreds) => write(DEVICE_KEY, JSON.stringify(creds)),
  clear: () => write(DEVICE_KEY, null),
}

/** Trẻ đang được chọn ở dashboard phụ huynh (chỉ là lựa chọn giao diện, không phải dữ liệu của máy chủ). */
export const selectedChild = {
  get: (): string => read(CHILD_KEY) ?? '',
  set: (id: string) => write(CHILD_KEY, id),
}
