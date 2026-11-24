import { describe, expect, it } from 'vitest'
import { reducer } from './reducer.ts'
import { createSeed } from './seed.ts'
import { normalizePathRule, validatePathRule } from './validation.ts'

describe('chặn theo đường dẫn ở proxy HTTP (đề F2, điểm cộng)', () => {
  it('chuẩn hóa giống máy chủ: bỏ http(s)://, tên miền chữ thường, giữ đường dẫn, bỏ ? # và / cuối', () => {
    expect(normalizePathRule(' https://www.YouTube.com/Shorts/?x=1#a ')).toBe('www.youtube.com/Shorts')
    expect(validatePathRule('youtube.com/shorts', [])).toBeNull()
  })

  it('thiếu đường dẫn, tên miền sai hay trùng thì báo rõ', () => {
    expect(validatePathRule('youtube.com/', [])).toContain('Cần có phần sau tên miền')
    expect(validatePathRule('không hợp lệ/abc', [])).toBe('Tên miền không hợp lệ.')
    expect(validatePathRule('youtube.com/shorts', ['youtube.com/shorts'])).toBe('Đường dẫn đã có trong danh sách.')
  })

  it('đổi danh sách được ghi nhật ký cho trẻ thấy', () => {
    const s = createSeed()
    const policy = { ...s.policies['child-an']!, blockedPaths: ['youtube.com/shorts'] }
    expect(reducer(s, { type: 'savePolicy', childId: 'child-an', policy }).audit.at(-1)).toMatchObject({ actor: 'parent', action: 'Đổi danh sách đường dẫn' })
  })
})
