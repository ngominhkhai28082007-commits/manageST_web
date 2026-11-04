// Nơi giữ "chìa khóa" của hai bên trong trình duyệt. Mỗi cái một khóa riêng, để cùng một trình duyệt có thể
// vừa là phụ huynh (token đăng nhập) vừa giả lập máy của trẻ (token thiết bị) khi trình bày.

const PARENT_KEY = 'gio-xanh:token'
const DEVICE_KEY = 'gio-xanh:device'
const CHILD_KEY = 'gio-xanh:child'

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

export const PARENT_TOKEN_KEY = PARENT_KEY
export const DEVICE_CREDS_KEY = DEVICE_KEY

export const parentToken = {
  get: (): string | null => read(PARENT_KEY),
  set: (token: string) => write(PARENT_KEY, token),
  clear: () => write(PARENT_KEY, null),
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
