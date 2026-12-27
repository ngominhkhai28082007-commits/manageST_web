import { describe, expect, it } from 'vitest'
import { createSeed } from './seed.ts'
import { normalizeDomain, parentPasswordError, validateAppLimit, validateDomain, validateEmail, validateRegister } from './validation.ts'

describe('parentPasswordError', () => {
  it('đúng mật khẩu thì không có lỗi, sai thì báo', () => {
    expect(parentPasswordError(createSeed(), 'matkhau123')).toBeNull()
    expect(parentPasswordError(createSeed(), 'sai')).toBe('Mật khẩu chưa đúng.')
  })

  it('tài khoản Google không có mật khẩu: nói rõ phải làm gì thay vì báo sai mật khẩu', () => {
    const google = { ...createSeed(), accounts: [{ phone: '', username: 'me@gmail.com', googleEmail: 'me@gmail.com', displayName: 'Mẹ' }] }
    expect(parentPasswordError(google, 'gì đó')).toContain('Google')
  })
})

describe('normalizeDomain', () => {
  it('bỏ giao thức, đường dẫn, cổng, viết thường', () => {
    expect(normalizeDomain('https://Game.Example/abc?x=1#top')).toBe('game.example')
    expect(normalizeDomain('  HTTP://video.example:8080/  ')).toBe('video.example')
    expect(normalizeDomain('tracuu.example.')).toBe('tracuu.example')
  })
})

describe('validateDomain', () => {
  it('tên miền hợp lệ, kể cả khi dán cả địa chỉ', () => {
    expect(validateDomain('game.example', [])).toBeNull()
    expect(validateDomain('https://Game.Example/abc', [])).toBeNull()
  })

  it('bỏ trống, có dấu cách hoặc thiếu phần đuôi thì báo lỗi dễ hiểu', () => {
    expect(validateDomain('', [])).toBe('Nhập tên miền.')
    expect(validateDomain('   ', [])).toBe('Nhập tên miền.')
    expect(validateDomain('khong hop le', [])).toBe('Tên miền không hợp lệ.')
    expect(validateDomain('chiotenmien', [])).toBe('Tên miền không hợp lệ.')
    expect(validateDomain('-sai.example', [])).toBe('Tên miền không hợp lệ.')
  })

  it('trùng với tên miền đã có (sau khi chuẩn hóa) thì báo đã có', () => {
    expect(validateDomain('game-online.example', ['game-online.example'])).toBe('Tên miền đã có trong danh sách.')
    expect(validateDomain('HTTPS://Game-Online.example/x', ['game-online.example'])).toBe('Tên miền đã có trong danh sách.')
  })
})

describe('validateAppLimit', () => {
  it('giới hạn phải là số phút nguyên, từ 1 tới quota của ngày', () => {
    expect(validateAppLimit('30', 240)).toBeNull()
    expect(validateAppLimit('240', 240)).toBeNull()
    expect(validateAppLimit('', 240)).toBe('Nhập số phút.')
    expect(validateAppLimit('0', 240)).toBe('Giới hạn phải từ 1 phút.')
    expect(validateAppLimit('300', 240)).toBe('Không vượt quota ngày (4 giờ).')
    expect(validateAppLimit('abc', 240)).toBe('Nhập số phút.')
  })
})

describe('validateRegister', () => {
  const accounts = createSeed().accounts

  it('báo đúng các lỗi như wireframe', () => {
    expect(validateRegister({ phone: '09123', username: 'an.me', password: 'matkhau123', confirm: 'khac' }, accounts)).toEqual({
      phone: 'Số điện thoại không hợp lệ.',
      username: 'Tên đăng nhập đã được dùng.',
      confirm: 'Mật khẩu nhập lại chưa khớp.',
    })
    expect(validateRegister({ phone: '0987654321', username: '12345', password: 'matkhau123', confirm: 'matkhau123' }, accounts).username).toBe(
      'Tên đăng nhập cần có ít nhất một chữ cái.',
    )
    expect(validateRegister({ phone: '0987654321', username: 'be.na', password: '123', confirm: '123' }, accounts).password).toBe(
      'Mật khẩu cần ít nhất 10 ký tự.',
    )
  })

  it('mật khẩu 9 ký tự bị từ chối, đủ 10 ký tự thì được (đề: tối thiểu 10)', () => {
    const base = { phone: '0987654321', username: 'be.na' }
    expect(validateRegister({ ...base, password: 'matkhau12', confirm: 'matkhau12' }, accounts).password).toBe('Mật khẩu cần ít nhất 10 ký tự.')
    expect(validateRegister({ ...base, password: 'matkhau123', confirm: 'matkhau123' }, accounts).password).toBeUndefined()
  })

  it('số điện thoại đã có tài khoản thì không đăng ký lại được, dù gõ có dấu cách', () => {
    expect(validateRegister({ phone: '0912 345 678', username: 'be.na', password: 'matkhau123', confirm: 'matkhau123' }, accounts).phone).toBe(
      'Số điện thoại đã được dùng.',
    )
  })

  it('đủ và đúng thì không có lỗi nào', () => {
    expect(validateRegister({ phone: '0987 654 321', username: 'be.na', password: 'matkhau123', confirm: 'matkhau123' }, accounts)).toEqual({})
  })
})

describe('validateEmail', () => {
  it('chỉ nhận dạng a@b.c', () => {
    expect(validateEmail('tenminhhoa@gmail.com')).toBeNull()
    expect(validateEmail('khong-phai-email')).toBe('Email không hợp lệ.')
  })
})
