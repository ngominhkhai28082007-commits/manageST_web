import type { AppState } from '../types.ts'

const isObject = (v: unknown): v is Record<string, unknown> => typeof v === 'object' && v !== null && !Array.isArray(v)

/**
 * Giữ nguyên các phần dữ liệu không đổi giữa hai lần hỏi máy chủ.
 *
 * Mỗi lần hỏi (polling) máy chủ trả về một cây dữ liệu hoàn toàn mới. Nếu đưa thẳng cho React thì mọi thứ đều
 * "thay đổi" dù nội dung y hệt: màn hình vẽ lại vô ích, và những chỗ so sánh theo địa chỉ (ví dụ bản nháp chính sách
 * đang sửa dở) tưởng dữ liệu vừa bị đổi. Hàm này trả về phần cũ cho mọi nhánh giống hệt, chỉ nhánh nào đổi mới là bản mới.
 */
export function shareStructure<T>(prev: unknown, next: T): T {
  if (prev === next) return next
  if (Array.isArray(prev) && Array.isArray(next)) {
    const merged = next.map((item, i) => shareStructure(prev[i], item))
    return (merged.length === prev.length && merged.every((item, i) => item === prev[i]) ? prev : merged) as T
  }
  if (isObject(prev) && isObject(next)) {
    const keys = Object.keys(next)
    const merged: Record<string, unknown> = {}
    for (const key of keys) merged[key] = shareStructure(prev[key], next[key])
    const same = keys.length === Object.keys(prev).length && keys.every((key) => merged[key] === prev[key])
    return (same ? prev : merged) as T
  }
  return next
}

/** Trạng thái trước lần đồng bộ đầu tiên (hoặc khi chưa đăng nhập / chưa ghép nối): chưa có gì. */
export function emptyState(): AppState {
  return {
    version: 1,
    now: '2000-01-01T00:00:00',
    accounts: [],
    selectedChildId: '',
    children: [],
    devices: [],
    policies: {},
    domainCategories: {},
    usage: {},
    requests: [],
    commands: [],
    audit: [],
    deletions: [],
  }
}

/** Chọn trẻ đang xem: ưu tiên lựa chọn của người dùng nếu trẻ đó còn tồn tại, không thì trẻ đầu tiên. */
export function pickChild(state: Pick<AppState, 'children'>, wanted: string): string {
  return state.children.some((c) => c.id === wanted) ? wanted : (state.children[0]?.id ?? '')
}
