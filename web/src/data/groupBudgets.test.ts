import { describe, expect, it } from 'vitest'
import { reducer } from './reducer.ts'
import { activeAppBlock, countedToday, groupUsedToday, remainingToday, usedToday } from './selectors.ts'
import { createSeed } from './seed.ts'
import type { AppState } from './types.ts'

function withBudgets(s: AppState, budgets: Record<string, number>, free: string[]): AppState {
  const policy = s.policies['child-an']!
  return { ...s, policies: { ...s.policies, 'child-an': { ...policy, groupBudgets: budgets, quotaFreeGroups: free as never } } }
}

describe('ngân sách theo nhóm ứng dụng (đề F1.6)', () => {
  it('học tập không tính vào quota chung, giống máy chủ và agent', () => {
    const s = createSeed()
    const learning = groupUsedToday(s, 'child-an', 'Học tập')
    expect(learning).toBeGreaterThan(0)
    const free = withBudgets(s, {}, ['Học tập'])
    expect(countedToday(free, 'child-an')).toBe(usedToday(s, 'child-an') - learning)
    expect(remainingToday(free, 'child-an')).toBeGreaterThan(remainingToday(s, 'child-an'))
  })

  it('trò chơi có bộ đếm riêng: hết 45 phút thì cả nhóm bị chặn, nhóm khác vẫn dùng', () => {
    const seeded = withBudgets(createSeed(), { 'Trò chơi': 45 }, [])
    // Bỏ khung giờ để chỉ còn ngân sách nhóm quyết định (khung "Giờ học" của dữ liệu mẫu đang chặn trò chơi lúc 20:30).
    const s = { ...seeded, policies: { ...seeded.policies, 'child-an': { ...seeded.policies['child-an']!, schedules: [] } } }
    const games = s.policies['child-an']!.apps.filter((a) => a.group === 'Trò chơi' && a.rule !== 'block')
    expect(groupUsedToday(s, 'child-an', 'Trò chơi')).toBeGreaterThanOrEqual(45)
    expect(activeAppBlock(s, 'child-an', games[0]!.id)?.reason).toContain('cho nhóm Trò chơi')
    const learning = s.policies['child-an']!.apps.find((a) => a.group === 'Học tập')!
    expect(activeAppBlock(s, 'child-an', learning.id)).toBeNull()
  })

  it('đổi ngân sách được ghi nhật ký cho trẻ thấy', () => {
    const s = createSeed()
    const policy = { ...s.policies['child-an']!, groupBudgets: { 'Trò chơi': 30 } }
    const next = reducer(s, { type: 'savePolicy', childId: 'child-an', policy })
    expect(next.audit.at(-1)).toMatchObject({ actor: 'parent', action: 'Đổi ngân sách nhóm ứng dụng' })
  })
})
