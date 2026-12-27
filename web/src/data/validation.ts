import { formatDuration } from '../lib/time.ts'
import type { Account, AppState } from './types.ts'

export { isScheduleOverlap } from './schedule.ts'

// Mỗi hàm trả về câu báo lỗi dễ hiểu bằng tiếng Việt, hoặc null nếu giá trị hợp lệ.

/** Nhiệm vụ: tên ngắn và số phút thưởng, giống máy chủ (`MissionIn`). */
export const MISSION_TITLE_MAX = 80
export const MISSION_MIN_MINUTES = 5
export const MISSION_MAX_MINUTES = 120

export function validateMission(title: string, minutes: number): string | null {
  const t = title.trim()
  if (!t) return 'Viết việc cần làm, ví dụ "Dọn góc học tập".'
  if (t.length > MISSION_TITLE_MAX) return `Tên nhiệm vụ tối đa ${MISSION_TITLE_MAX} ký tự.`
  if (!Number.isInteger(minutes) || minutes < MISSION_MIN_MINUTES || minutes > MISSION_MAX_MINUTES) {
    return `Phút thưởng từ ${MISSION_MIN_MINUTES} đến ${MISSION_MAX_MINUTES}.`
  }
  return null
}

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

/** Độ dài tối thiểu khi ĐẶT mật khẩu (đăng ký, quên mật khẩu). Máy chủ kiểm cùng số này ở schemas.py; lúc đăng nhập không kiểm độ dài. */
export const MIN_PASSWORD_LENGTH = 10

export function validatePassword(value: string): string | null {
  return value.length >= MIN_PASSWORD_LENGTH ? null : `Mật khẩu cần ít nhất ${MIN_PASSWORD_LENGTH} ký tự.`
}

export function validatePasswordConfirm(password: string, confirm: string): string | null {
  return password === confirm ? null : 'Mật khẩu nhập lại chưa khớp.'
}

/** Mã ghép nối 8 ký tự (đề mục 4.3 P1), giống máy chủ: chữ in hoa và số, bỏ 0/O, 1/I/L, U để đọc qua điện thoại không nhầm. */
export const PAIRING_ALPHABET = 'ABCDEFGHJKMNPQRSTVWXYZ23456789'
export const PAIRING_LENGTH = 8

/** "abcd-efgh", "ABCD EFGH" đều là một mã: viết hoa, bỏ gạch và khoảng trắng. */
export function normalizePairingCode(value: string): string {
  return value.toUpperCase().replace(/[\s-]/g, '')
}

export function validatePairingCode(value: string): string | null {
  const code = normalizePairingCode(value)
  if (code.length !== PAIRING_LENGTH) return 'Nhập đủ 8 ký tự.'
  return [...code].every((ch) => PAIRING_ALPHABET.includes(ch)) ? null : 'Mã chỉ gồm chữ in hoa và số, không có 0, O, 1, I, L, U.'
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

/** Phụ huynh gõ mật khẩu trên máy trẻ để gỡ app (bản không có máy chủ). Trả câu báo lỗi, hoặc null nếu đúng. */
export function parentPasswordError(state: Pick<AppState, 'accounts' | 'sessionUser'>, password: string): string | null {
  const account = state.accounts.find((a) => a.username === state.sessionUser) ?? state.accounts[0]
  if (account && account.password === undefined) {
    return 'Tài khoản này đăng nhập bằng Google nên không có mật khẩu. Bố mẹ hãy gỡ máy này trong trang của bố mẹ, mục Chính sách.'
  }
  return account?.password === password ? null : 'Mật khẩu chưa đúng.'
}

/** "https://Game.Example:8080/abc?x=1" -> "game.example". Phụ huynh hay dán cả địa chỉ, nên ta chỉ giữ tên miền. */
export function normalizeDomain(value: string): string {
  return value
    .trim()
    .toLowerCase()
    .replace(/^[a-z][a-z0-9+.-]*:\/\//, '')
    .split(/[/?#]/)[0]!
    .replace(/:\d+$/, '')
    .replace(/\.$/, '')
}

// Mỗi phần cách nhau bằng dấu chấm: chữ, số, gạch nối ở giữa; phần đuôi toàn chữ, ít nhất 2 ký tự.
const DOMAIN_PATTERN = /^(?=.{1,253}$)([a-z0-9]([a-z0-9-]{0,61}[a-z0-9])?\.)+[a-z]{2,}$/

/** Kiểm tra tên miền sắp thêm vào danh sách. `existing` là các tên miền đã có (đã ở dạng chuẩn). */
export function validateDomain(value: string, existing: readonly string[]): string | null {
  const domain = normalizeDomain(value)
  if (!domain) return 'Nhập tên miền.'
  if (!DOMAIN_PATTERN.test(domain)) return 'Tên miền không hợp lệ.'
  if (existing.includes(domain)) return 'Tên miền đã có trong danh sách.'
  return null
}

/** "https://www.YouTube.com/shorts/?x" thành "www.youtube.com/shorts": giống máy chủ (`schemas.validate_path_rule`). */
export function normalizePathRule(value: string): string {
  const text = value.trim().replace(/^https?:\/\//i, '')
  const slash = text.indexOf('/')
  if (slash < 0) return normalizeDomain(text)
  const path = text.slice(slash).split(/[?#]/)[0]!.replace(/\/+$/, '')
  return normalizeDomain(text.slice(0, slash)) + path
}

export function validatePathRule(value: string, existing: readonly string[]): string | null {
  const rule = normalizePathRule(value)
  const slash = rule.indexOf('/')
  if (!rule) return 'Nhập tên miền và đường dẫn, ví dụ youtube.com/shorts.'
  if (slash < 0) return 'Cần có phần sau tên miền, ví dụ youtube.com/shorts. Muốn chặn cả trang thì thêm vào danh sách tên miền.'
  if (!DOMAIN_PATTERN.test(rule.slice(0, slash))) return 'Tên miền không hợp lệ.'
  if (rule.length > 200) return 'Tối đa 200 ký tự.'
  if (existing.includes(rule)) return 'Đường dẫn đã có trong danh sách.'
  return null
}

/** Giới hạn dùng một ứng dụng mỗi ngày: số phút nguyên, ít nhất 1 và không vượt quota của ngày. */
export function validateAppLimit(value: string, dailyQuota: number): string | null {
  const v = value.trim()
  if (!/^\d+$/.test(v)) return 'Nhập số phút.'
  const n = Number(v)
  if (n < 1) return 'Giới hạn phải từ 1 phút.'
  if (n > dailyQuota) return `Không vượt quota ngày (${formatDuration(dailyQuota)}).`
  return null
}

export type RegisterForm = { phone: string; username: string; password: string; confirm: string }
export type RegisterErrors = Partial<Record<keyof RegisterForm, string>>

/** Kiểm tra cả biểu mẫu đăng ký một lượt; mỗi ô có lỗi thì có một câu báo riêng. Không có lỗi nào thì trả về object rỗng. */
export function validateRegister(f: RegisterForm, accounts: readonly Account[]): RegisterErrors {
  const errors: RegisterErrors = {}
  const phone = validatePhone(f.phone) ?? (accounts.some((a) => a.phone === digitsOnly(f.phone)) ? 'Số điện thoại đã được dùng.' : null)
  const username = validateUsername(f.username, accounts)
  const password = validatePassword(f.password)
  const confirm = validatePasswordConfirm(f.password, f.confirm)
  if (phone) errors.phone = phone
  if (username) errors.username = username
  if (password) errors.password = password
  if (confirm) errors.confirm = confirm
  return errors
}

/** Email Google giả lập: chỉ kiểm tra dạng a@b.c. */
export function validateEmail(value: string): string | null {
  return /^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(value.trim()) ? null : 'Email không hợp lệ.'
}
