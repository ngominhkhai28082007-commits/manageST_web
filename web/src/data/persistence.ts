import { isValidIso } from '../lib/time.ts'
import type { Action } from './actions.ts'
import { reducer } from './reducer.ts'
import { createSeed } from './seed.ts'
import type { AppState } from './types.ts'

/** Khóa lưu trong trình duyệt. Đổi số phiên bản khi sửa cấu trúc dữ liệu để dữ liệu cũ tự bị bỏ. */
export const STORAGE_KEY = 'gio-xanh:v1'

type ReadStorage = Pick<Storage, 'getItem'>
type WriteStorage = Pick<Storage, 'getItem' | 'setItem'>

const isObject = (v: unknown): v is Record<string, unknown> => typeof v === 'object' && v !== null && !Array.isArray(v)

/** Kiểm tra vừa đủ để màn hình không bị sập: đúng phiên bản, đủ các mảng và bảng chính. */
function isAppState(v: unknown): v is AppState {
  if (!isObject(v) || v.version !== 1) return false
  if (typeof v.now !== 'string' || !isValidIso(v.now)) return false
  if (typeof v.selectedChildId !== 'string') return false
  for (const key of ['accounts', 'children', 'devices', 'requests', 'commands', 'audit', 'deletions']) {
    if (!Array.isArray(v[key])) return false
  }
  if (!isObject(v.policies) || !isObject(v.usage) || !isObject(v.domainCategories)) return false
  for (const policy of Object.values(v.policies)) {
    if (!isObject(policy) || !isObject(policy.dailyQuota) || !Array.isArray(policy.apps) || !Array.isArray(policy.schedules)) return false
    if (!isObject(policy.categoryRules) || !Array.isArray(policy.allowDomains)) return false // lưu từ trước khi có nhóm tên miền
  }
  return Object.values(v.usage).every((days) => Array.isArray(days))
}

function readRaw(storage: ReadStorage): string | null {
  try {
    return storage.getItem(STORAGE_KEY)
  } catch {
    return null // trình duyệt chặn lưu trữ (ví dụ chế độ riêng tư): coi như chưa có gì
  }
}

/** Đọc dữ liệu đã lưu. JSON hỏng, sai phiên bản hoặc thiếu phần quan trọng thì quay về dữ liệu mẫu, không để ra màn trắng. */
export function loadState(storage: ReadStorage): AppState {
  const raw = readRaw(storage)
  if (!raw) return createSeed()
  try {
    const parsed: unknown = JSON.parse(raw)
    return isAppState(parsed) ? parsed : createSeed()
  } catch {
    return createSeed()
  }
}

/**
 * Áp một hành động lên bản MỚI NHẤT trong storage rồi ghi lại.
 * Hai tab cùng ghi một lúc thì thay đổi của tab nào cũng được giữ, vì mỗi lần đều đọc lại trước khi ghi.
 */
export function commit(storage: WriteStorage, action: Action): AppState {
  const current = loadState(storage)
  const next = reducer(current, action)
  if (next !== current) {
    try {
      storage.setItem(STORAGE_KEY, JSON.stringify(next))
    } catch {
      // Bộ nhớ đầy hoặc bị chặn: tab này vẫn chạy tiếp bình thường, chỉ là không lưu và không đồng bộ được.
    }
  }
  return next
}

/** Nếu dữ liệu đang lưu bị hỏng thì ghi đè bằng dữ liệu mẫu, để các lần đọc sau không phải đoán lại. */
export function repairIfNeeded(storage: WriteStorage): void {
  const raw = readRaw(storage)
  if (raw === null) return
  let valid = false
  try {
    valid = isAppState(JSON.parse(raw))
  } catch {
    valid = false
  }
  if (valid) return
  try {
    storage.setItem(STORAGE_KEY, JSON.stringify(createSeed()))
  } catch {
    // không ghi được thì thôi
  }
}

/** Kho tạm trong bộ nhớ, dùng khi trình duyệt không cho dùng localStorage. */
export function createMemoryStorage(): WriteStorage {
  const data = new Map<string, string>()
  return {
    getItem: (key) => data.get(key) ?? null,
    setItem: (key, value) => void data.set(key, value),
  }
}

/** localStorage nếu dùng được, không thì kho tạm trong bộ nhớ. */
export function pickStorage(): WriteStorage {
  try {
    const probe = '__gio-xanh-probe__'
    window.localStorage.setItem(probe, '1')
    window.localStorage.removeItem(probe)
    return window.localStorage
  } catch {
    return createMemoryStorage()
  }
}
