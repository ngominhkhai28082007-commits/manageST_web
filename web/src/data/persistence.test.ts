import { describe, expect, it } from 'vitest'
import { commit, createMemoryStorage, loadState, repairIfNeeded, STORAGE_KEY } from './persistence.ts'
import { createSeed } from './seed.ts'

function fakeStorage(initial: Record<string, string> = {}) {
  const data = new Map(Object.entries(initial))
  return {
    getItem: (k: string) => data.get(k) ?? null,
    setItem: (k: string, v: string) => void data.set(k, v),
    raw: () => data.get(STORAGE_KEY),
  }
}

describe('loadState', () => {
  it('chưa có gì thì dùng dữ liệu mẫu', () => {
    expect(loadState(fakeStorage())).toEqual(createSeed())
  })
  it('JSON hỏng hoặc sai phiên bản thì quay về dữ liệu mẫu', () => {
    expect(loadState(fakeStorage({ [STORAGE_KEY]: '{oops' })).version).toBe(1)
    expect(loadState(fakeStorage({ [STORAGE_KEY]: '{oops' }))).toEqual(createSeed())
    expect(loadState(fakeStorage({ [STORAGE_KEY]: JSON.stringify({ version: 0 }) }))).toEqual(createSeed())
  })
  it('thiếu phần quan trọng hoặc sai kiểu cũng không làm sập', () => {
    const broken = [
      'null',
      '[]',
      '"chuoi"',
      JSON.stringify({ ...createSeed(), requests: 'x' }),
      JSON.stringify({ ...createSeed(), policies: { 'child-an': {} } }),
      JSON.stringify({ ...createSeed(), now: 'hôm qua' }),
      JSON.stringify({ ...createSeed(), usage: { 'child-an': 5 } }),
    ]
    for (const raw of broken) expect(loadState(fakeStorage({ [STORAGE_KEY]: raw }))).toEqual(createSeed())
  })
  it('storage ném lỗi khi đọc thì vẫn dùng được dữ liệu mẫu', () => {
    const angry = { getItem: () => { throw new Error('bị chặn') } }
    expect(loadState(angry)).toEqual(createSeed())
  })
})

describe('commit', () => {
  it('ghi lại và đọc ra đúng thay đổi', () => {
    const mem = fakeStorage()
    commit(mem, { type: 'rejectRequest', requestId: 'req-2' })
    expect(loadState(mem).requests.find((r) => r.id === 'req-2')!.status).toBe('rejected')
  })

  it('hai tab cùng ghi: giữ cả hai thay đổi', () => {
    const mem = fakeStorage()
    commit(mem, { type: 'rejectRequest', requestId: 'req-2' }) // tab phụ huynh
    commit(mem, { type: 'cancelRequest', requestId: 'req-1' }) // tab trẻ (bộ nhớ của tab này vẫn là bản cũ)
    const final = loadState(mem)
    expect(final.requests.find((r) => r.id === 'req-2')!.status).toBe('rejected')
    expect(final.requests.find((r) => r.id === 'req-1')!.status).toBe('cancelled')
  })

  it('hành động không đổi gì thì không ghi', () => {
    const mem = fakeStorage()
    commit(mem, { type: 'selectChild', childId: 'child-an' })
    expect(mem.raw()).toBeUndefined()
  })

  it('không ghi được (đầy bộ nhớ, bị chặn) thì vẫn trả về state mới, không ném lỗi', () => {
    const full = { getItem: () => null, setItem: () => { throw new Error('QuotaExceededError') } }
    const next = commit(full, { type: 'rejectRequest', requestId: 'req-2' })
    expect(next.requests.find((r) => r.id === 'req-2')!.status).toBe('rejected')
  })

  it('dữ liệu đang lưu bị hỏng thì hành động chạy trên dữ liệu mẫu và ghi đè bản hỏng', () => {
    const mem = fakeStorage({ [STORAGE_KEY]: '{oops' })
    commit(mem, { type: 'rejectRequest', requestId: 'req-2' })
    expect(loadState(mem).requests.find((r) => r.id === 'req-2')!.status).toBe('rejected')
  })
})

describe('repairIfNeeded', () => {
  it('ghi đè bản hỏng bằng dữ liệu mẫu, và không đụng vào bản tốt', () => {
    const bad = fakeStorage({ [STORAGE_KEY]: '{oops' })
    repairIfNeeded(bad)
    expect(JSON.parse(bad.raw()!).version).toBe(1)

    const good = fakeStorage()
    commit(good, { type: 'rejectRequest', requestId: 'req-2' })
    const before = good.raw()
    repairIfNeeded(good)
    expect(good.raw()).toBe(before)

    const empty = fakeStorage()
    repairIfNeeded(empty)
    expect(empty.raw()).toBeUndefined()
  })
})

describe('createMemoryStorage', () => {
  it('lưu và đọc trong bộ nhớ', () => {
    const mem = createMemoryStorage()
    expect(mem.getItem('a')).toBeNull()
    mem.setItem('a', '1')
    expect(mem.getItem('a')).toBe('1')
  })
})
