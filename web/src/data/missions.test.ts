import { describe, expect, it } from 'vitest'
import { describeParentAction } from '../child/parentActionText.ts'
import type { Action } from './actions.ts'
import { deviceCall, parentCall } from './remote/calls.ts'
import { reducer } from './reducer.ts'
import { missionsOf } from './selectors.ts'
import { createSeed } from './seed.ts'
import type { AppState } from './types.ts'
import { validateMission } from './validation.ts'

const run = (s: AppState, ...actions: Action[]): AppState => actions.reduce((acc, a) => reducer(acc, a), s)
const assign = (s: AppState, title = 'Dọn góc học tập', minutes = 15) => run(s, { type: 'assignMission', childId: 'child-an', title, minutes })

describe('nhiệm vụ có thưởng giờ (đề F1, điểm cộng)', () => {
  it('giao, trẻ báo xong, phụ huynh duyệt thì có lệnh cộng giờ tới máy của trẻ', () => {
    let s = assign(createSeed())
    const [mission] = missionsOf(s, 'child-an')
    expect(mission).toMatchObject({ title: 'Dọn góc học tập', minutes: 15, status: 'open' })
    expect(run(s, { type: 'approveMission', missionId: mission!.id })).toBe(s) // chưa báo xong thì chưa duyệt được

    s = run(s, { type: 'missionDone', missionId: mission!.id }, { type: 'approveMission', missionId: mission!.id })
    expect(missionsOf(s, 'child-an')[0]?.status).toBe('approved')
    expect(s.commands.at(-1)).toMatchObject({ kind: 'grant-time', minutes: 15, deviceId: 'device-an-pc' })
  })

  it('trả lại thì về "đang làm"; hủy thì biến mất; mọi bước trẻ đọc được trong nhật ký', () => {
    let s = assign(createSeed())
    const id = missionsOf(s, 'child-an')[0]!.id
    s = run(s, { type: 'missionDone', missionId: id }, { type: 'returnMission', missionId: id })
    expect(missionsOf(s, 'child-an')[0]?.status).toBe('open')
    s = run(s, { type: 'cancelMission', missionId: id })
    expect(missionsOf(s, 'child-an')).toEqual([])
    const steps = s.audit.filter((e) => e.action.includes('nhiệm vụ'))
    expect(steps.map((e) => e.actor)).toEqual(['parent', 'child', 'parent', 'parent'])
    expect(steps.filter((e) => e.actor === 'parent').map((e) => describeParentAction(e).text)).toEqual([
      'Bố mẹ giao cho bạn một nhiệm vụ',
      'Bố mẹ trả lại nhiệm vụ để bạn làm nốt',
      'Bố mẹ hủy một nhiệm vụ',
    ])
  })

  it('tên rỗng hay số phút ngoài 5 tới 120 bị từ chối, giống máy chủ', () => {
    const s = createSeed()
    expect(assign(s, '   ')).toBe(s)
    expect(assign(s, 'Rửa bát', 500)).toBe(s)
    expect(validateMission('Rửa bát', 15)).toBeNull()
  })

  it('chờ duyệt đứng đầu danh sách, rồi đang làm, rồi đã thưởng', () => {
    let s = assign(assign(createSeed(), 'Việc A'), 'Việc B')
    const [a, b] = missionsOf(s, 'child-an')
    s = run(s, { type: 'missionDone', missionId: b!.id })
    expect(missionsOf(s, 'child-an').map((m) => m.title)).toEqual(['Việc B', 'Việc A'])
    expect(a!.title).toBe('Việc A')
  })

  it('gọi đúng API: phụ huynh bằng phiên, trẻ bằng token máy', () => {
    const s = createSeed()
    expect(parentCall({ type: 'assignMission', childId: 'c1', title: ' Rửa bát ', minutes: 10 }, s)).toEqual({
      method: 'POST',
      path: '/children/c1/missions',
      body: { title: 'Rửa bát', minutes: 10 },
    })
    expect(parentCall({ type: 'returnMission', missionId: 'm1' }, s)).toMatchObject({ method: 'POST', path: '/missions/m1/return' })
    expect(parentCall({ type: 'cancelMission', missionId: 'm1' }, s)).toMatchObject({ method: 'DELETE', path: '/missions/m1' })
    expect(deviceCall({ type: 'missionDone', missionId: 'm1' }, s)).toMatchObject({ method: 'POST', path: '/missions/m1/done' })
  })
})
