import { describe, expect, it } from 'vitest'
import { CATEGORY_ORDER, DEFAULT_CATEGORY_RULES, categoryOf, countByCategory, openSite } from './categories.ts'
import { loadState } from './persistence.ts'
import { createSeed } from './seed.ts'
import { domainBlockReason, isDomainBlocked } from './selectors.ts'

describe('nhóm tên miền (đề F2.4)', () => {
  const table = createSeed().domainCategories

  it('mục khớp dài nhất thắng, tên miền con theo nhóm của tên miền mẹ, không khớp thì chưa phân loại', () => {
    expect(categoryOf('www.facebook.com', table)).toBe('mang_xa_hoi')
    expect(categoryOf('scholar.google.com', table)).toBe('giao_duc')
    expect(categoryOf('www.google.com', table)).toBe('chua_phan_loai')
    expect(categoryOf('notfacebook.com', table)).toBe('chua_phan_loai')
  })

  it('trẻ mới có sẵn mặc định 6–11 tuổi: chặn mạng xã hội và nội dung không phù hợp', () => {
    const s = createSeed()
    expect(s.policies['child-minh']!.categoryRules).toEqual(DEFAULT_CATEGORY_RULES)
    expect(isDomainBlocked(s, 'child-minh', 'm.facebook.com')).toBe(true)
    expect(isDomainBlocked(s, 'child-minh', 'nhom5-mau-01.example')).toBe(true)
    expect(isDomainBlocked(s, 'child-minh', 'www.khanacademy.org')).toBe(false)
    expect(isDomainBlocked(s, 'child-minh', 'roblox.com')).toBe(false)
    expect(domainBlockReason(s.policies['child-minh']!, table, 'tiktok.com')).toEqual({ kind: 'category', category: 'mang_xa_hoi' })
  })

  it('ngoại lệ "luôn cho phép" mở đúng trang đó, cả nhóm vẫn bị chặn', () => {
    const s = createSeed()
    s.policies['child-minh']!.allowDomains = ['facebook.com']
    expect(isDomainBlocked(s, 'child-minh', 'www.facebook.com')).toBe(false)
    expect(isDomainBlocked(s, 'child-minh', 'tiktok.com')).toBe(true)
  })

  it('chế độ chỉ cho phép: nhóm không áp dụng', () => {
    const s = createSeed()
    const policy = s.policies['child-minh']!
    policy.domainMode = 'allowlist'
    policy.domains = ['facebook.com']
    expect(isDomainBlocked(s, 'child-minh', 'facebook.com')).toBe(false)
    expect(isDomainBlocked(s, 'child-minh', 'khanacademy.org')).toBe(true)
  })

  it('duyệt mở một trang thuộc nhóm bị chặn thì thêm ngoại lệ; trang thuộc nhóm được phép thì chỉ bỏ khỏi danh sách chặn', () => {
    const policy = createSeed().policies['child-an']!
    expect(openSite(policy, table, 'tiktok.com').allowDomains).toEqual(['tiktok.com'])
    const opened = openSite(policy, table, 'game-online.example')
    expect(opened.domains).not.toContain('game-online.example')
    expect(opened.allowDomains).toEqual([])
  })

  it('đếm số trang của từng nhóm trong bảng', () => {
    const counts = countByCategory(table)
    expect(CATEGORY_ORDER.every((c) => counts[c] > 0)).toBe(true)
    expect(Object.values(counts).reduce((a, b) => a + b, 0)).toBe(Object.keys(table).length)
  })

  it('dữ liệu bấm thử lưu từ trước khi có nhóm thì bỏ, quay về dữ liệu mẫu', () => {
    const old = createSeed() as unknown as Record<string, unknown>
    for (const policy of Object.values(old.policies as Record<string, Record<string, unknown>>)) delete policy.categoryRules
    const stored = { getItem: () => JSON.stringify(old) }
    expect(loadState(stored).policies['child-an']!.categoryRules).toEqual(DEFAULT_CATEGORY_RULES)
  })
})
