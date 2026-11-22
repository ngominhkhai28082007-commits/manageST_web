import { describe, expect, it } from 'vitest'
import { describeParentAction } from '../child/parentActionText.ts'
import { addMinutes, dayKeyOf } from '../lib/time.ts'
import type { Action } from './actions.ts'
import { parentCall } from './remote/calls.ts'
import { reducer } from './reducer.ts'
import { activeAppBlock, activeReminder, lockInfo, pauseEnd } from './selectors.ts'
import { createSeed } from './seed.ts'
import type { AppState } from './types.ts'

const run = (s: AppState, ...actions: Action[]): AppState => actions.reduce((acc, a) => reducer(acc, a), s)
const advance = (s: AppState, times = 2): AppState =>
  Array.from({ length: times }).reduce<AppState>((acc) => reducer(acc, { type: 'advanceCommands' }), s)

/** Bé An đã dùng hết giờ hôm nay: không tạm nghỉ thì máy khóa. */
function timeUp(): AppState {
  const s = createSeed()
  const policy = s.policies['child-an']!
  const dailyQuota = { ...policy.dailyQuota, [dayKeyOf(s.now)]: 0 }
  return { ...s, policies: { ...s.policies, 'child-an': { ...policy, dailyQuota, schedules: [] } } }
}

describe('tạm nghỉ của phụ huynh 2 giờ (đề F4, điểm cộng)', () => {
  it('ghi nhật ký ngay, nhưng chỉ có hiệu lực khi máy đã áp dụng lệnh', () => {
    let s = run(timeUp(), { type: 'pauseDevice', deviceId: 'device-an-pc' })
    expect(s.commands.at(-1)).toMatchObject({ kind: 'pause', minutes: 120, state: 'sent' })
    expect(s.audit.at(-1)).toMatchObject({ actor: 'parent', action: 'Tạm nghỉ kiểm soát 2 giờ', childId: 'child-an' })
    expect(lockInfo(s, 'child-an')?.reason).toBe('quota')
    s = advance(s)
    expect(pauseEnd(s, 'child-an')).toBe(addMinutes(s.now, 120))
    expect(lockInfo(s, 'child-an')).toBeNull()
    expect(activeReminder(s, 'child-an')).toBeNull()
  })

  it('kết thúc sớm thì khóa lại như cũ, và trẻ đọc được cả hai việc', () => {
    let s = advance(run(timeUp(), { type: 'pauseDevice', deviceId: 'device-an-pc' }))
    s = advance(run(s, { type: 'resumeDevice', deviceId: 'device-an-pc' }))
    expect(pauseEnd(s, 'child-an')).toBeNull()
    expect(lockInfo(s, 'child-an')?.reason).toBe('quota')
    const told = s.audit.filter((e) => e.action.includes('tạm nghỉ') || e.action.includes('Tạm nghỉ')).map((e) => describeParentAction(e).text)
    expect(told).toEqual(['Bố mẹ cho tạm nghỉ 2 giờ: không tính giới hạn thời gian', 'Bố mẹ kết thúc tạm nghỉ'])
  })

  it('hết 2 giờ thì tự hết, không cần ai bấm', () => {
    const s = advance(run(timeUp(), { type: 'pauseDevice', deviceId: 'device-an-pc' }))
    const later = { ...s, now: addMinutes(s.now, 121) }
    expect(pauseEnd(later, 'child-an')).toBeNull()
    expect(lockInfo(later, 'child-an')?.reason).toBe('quota')
  })

  it('ứng dụng bị chặn hẳn vẫn bị chặn; giới hạn theo thời gian thì không', () => {
    const s = advance(run(createSeed(), { type: 'pauseDevice', deviceId: 'device-an-pc' }))
    const apps = s.policies['child-an']!.apps
    const blocked = apps.find((a) => a.rule === 'block')!
    expect(activeAppBlock(s, 'child-an', blocked.id)?.reason).toBe('Bố mẹ đã chặn ứng dụng này.')
    for (const app of apps.filter((a) => a.rule !== 'block')) expect(activeAppBlock(s, 'child-an', app.id)).toBeNull()
  })

  it('khóa ngay của phụ huynh thắng tạm nghỉ, giống agent', () => {
    const s = advance(run(timeUp(), { type: 'pauseDevice', deviceId: 'device-an-pc' }, { type: 'lockDevice', deviceId: 'device-an-pc' }), 4)
    expect(lockInfo(s, 'child-an')).toEqual({ reason: 'parent', unlockAt: null })
  })

  it('gọi đúng API của máy chủ', () => {
    expect(parentCall({ type: 'pauseDevice', deviceId: 'd 1' }, createSeed())).toMatchObject({ method: 'POST', path: '/devices/d%201/pause' })
    expect(parentCall({ type: 'resumeDevice', deviceId: 'd1' }, createSeed())).toMatchObject({ method: 'POST', path: '/devices/d1/resume' })
  })
})
