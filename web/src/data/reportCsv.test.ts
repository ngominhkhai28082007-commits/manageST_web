import { describe, expect, it } from 'vitest'
import { describeParentAction } from '../child/parentActionText.ts'
import { reducer } from './reducer.ts'
import { reportCsv, reportFileName } from './reportCsv.ts'
import { blockedCount, topApps, usageByDay } from './selectors.ts'
import { createSeed } from './seed.ts'

describe('xuất báo cáo (đề F3.6)', () => {
  const s = createSeed()

  it('CSV có đúng các con số màn Báo cáo đang hiện, mở được bằng Excel', () => {
    const csv = reportCsv(s, 'child-an', 7)
    expect(csv.startsWith('﻿')).toBe(true) // BOM để Excel đọc đúng tiếng Việt
    const lines = csv.slice(1).split('\r\n')
    const days = usageByDay(s, 'child-an', 7)
    expect(lines).toContain(`${days[0]!.date},${days[0]!.minutes},${Object.values(days[0]!.byGroup).join(',')},${days[0]!.quota}`)
    expect(lines.filter((l) => /^\d{4}-\d{2}-\d{2},/.test(l))).toHaveLength(7)
    expect(lines).toContain(`${topApps(s, 'child-an', '7d', 10)[0]!.name},${topApps(s, 'child-an', '7d', 10)[0]!.minutes}`)
    expect(lines).toContain(`Số lần bị chặn,${blockedCount(s, 'child-an', '7d')}`)
    expect(reportFileName(s, 30)).toMatch(/^bao-cao-30-ngay-\d{4}-\d{2}-\d{2}\.csv$/)
  })

  it('ô có dấu phẩy hay ngoặc kép được bọc đúng chuẩn CSV', () => {
    const tricky = { ...s, children: s.children.map((c) => (c.id === 'child-an' ? { ...c, name: 'An, "Bé"' } : c)) }
    expect(reportCsv(tricky, 'child-an', 7)).toContain('"An, ""Bé"""')
  })

  it('mỗi lần tải về được ghi nhật ký và trẻ đọc được bằng câu dễ hiểu', () => {
    const next = reducer(s, { type: 'exportReport', childId: 'child-an', range: 7, format: 'csv' })
    const entry = next.audit.at(-1)!
    expect(entry).toMatchObject({ actor: 'parent', childId: 'child-an', action: 'Xuất báo cáo', detail: 'Bé An · 7 ngày · CSV' })
    expect(describeParentAction(entry).text).toBe('Bố mẹ tải Báo cáo về máy (7 ngày, CSV)')
  })
})
