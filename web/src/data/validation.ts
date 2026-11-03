import type { Account } from './types.ts'

export { isScheduleOverlap } from './schedule.ts'

// Mỗi hàm trả về câu báo lỗi dễ hiểu bằng tiếng Việt, hoặc null nếu giá trị hợp lệ.

export const MIN_GRANT = 1
export const MAX_GRANT = 240

/** Ô "Đổi số phút": bỏ trống, bằng 0, âm, có chữ hoặc quá lớn đều bị từ chối. */
export function validateGrantMinutes(value: string): string | null {
  const v = value.trim()
  if (!/^\d+$/.test(v)) return 'Nhập số phút.'
  const n = Number(v)
  if (n < MIN_GRANT || n > MAX_GRANT) return `Số phút phải từ ${MIN_GRANT} đến ${MAX_GRANT}.`
  return null
}

/** Giữ lại chữ số (bỏ dấu cách, dấu chấm, gạch ngang). */
export function digitsOnly(value: string): string {
  return value.replace(/\D/g, '')
}

export function validatePhone(value: string): string | null {
  return /^0\d{9}$/.test(digitsOnly(value)) ? null : 'Số điện thoại không hợp lệ.'
}

export function validateUsername(value: string, accounts: readonly Account[]): string | null {
  const v = value.trim()
  if (!v) return 'Nhập tên đăng nhập.'
  if (v.length < 3) return 'Tên đăng nhập cần ít nhất 3 ký tự.'
  if (!/^[A-Za-z0-9._-]+$/.test(v)) return 'Chỉ dùng chữ không dấu, số, dấu chấm, gạch ngang và gạch dưới.'
  if (!/[A-Za-z]/.test(v)) return 'Tên đăng nhập cần có ít nhất một chữ cái.'
  if (accounts.some((a) => a.username.toLowerCase() === v.toLowerCase())) return 'Tên đăng nhập đã được dùng.'
  return null
}

export function validatePassword(value: string): string | null {
  return value.length >= 8 ? null : 'Mật khẩu cần ít nhất 8 ký tự.'
}

export function validatePasswordConfirm(password: string, confirm: string): string | null {
  return password === confirm ? null : 'Mật khẩu nhập lại chưa khớp.'
}

export function validatePairingCode(value: string): string | null {
  return digitsOnly(value).length === 6 ? null : 'Nhập đủ 6 số.'
}

export function validateChildName(value: string): string | null {
  return value.trim() ? null : 'Nhập tên của trẻ.'
}

export function validateDeviceName(value: string): string | null {
  return value.trim() ? null : 'Nhập tên thiết bị.'
}

export const MIN_BIRTH_YEAR = 2000

export function validateBirthYear(value: string, currentYear: number): string | null {
  const v = value.trim()
  if (!/^\d{4}$/.test(v)) return 'Nhập năm sinh gồm 4 chữ số.'
  const n = Number(v)
  if (n < MIN_BIRTH_YEAR || n > currentYear) return `Năm sinh từ ${MIN_BIRTH_YEAR} đến ${currentYear}.`
  return null
}

/** Tìm tài khoản theo số điện thoại, tên đăng nhập hoặc email Google. */
export function findAccount(accounts: readonly Account[], id: string): Account | undefined {
  const v = id.trim().toLowerCase()
  if (!v) return undefined
  const digits = digitsOnly(v)
  return accounts.find(
    (a) =>
      a.username.toLowerCase() === v ||
      a.googleEmail?.toLowerCase() === v ||
      (digits.length > 0 && a.phone !== '' && a.phone === digits),
  )
}

/** Đăng nhập đúng khi tìm thấy tài khoản có mật khẩu và mật khẩu khớp. Tài khoản Google không có mật khẩu riêng. */
export function verifyLogin(accounts: readonly Account[], id: string, password: string): Account | null {
  const account = findAccount(accounts, id)
  if (!account || account.password === undefined) return null
  return account.password === password ? account : null
}
