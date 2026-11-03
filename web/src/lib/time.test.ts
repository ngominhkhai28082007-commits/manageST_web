import { describe, expect, it } from 'vitest'
import {
  addMinutes,
  dateOf,
  dayKeyOf,
  formatClock,
  formatDate,
  formatDuration,
  formatShortHours,
  formatWhen,
  minutesOfDay,
  shiftDays,
} from './time.ts'

const now = '2026-10-22T20:30:00'

describe('formatDuration', () => {
  it('ghi giờ và phút bằng chữ', () => {
    expect(formatDuration(135)).toBe('2 giờ 15 phút')
    expect(formatDuration(60)).toBe('1 giờ')
    expect(formatDuration(45)).toBe('45 phút')
    expect(formatDuration(0)).toBe('0 phút')
  })
  it('số âm hoặc lẻ thì làm tròn về giá trị hợp lệ, không ra "-15 phút"', () => {
    expect(formatDuration(-15)).toBe('0 phút')
    expect(formatDuration(44.6)).toBe('45 phút')
  })
})

describe('formatShortHours', () => {
  it('ghi dạng ngắn 3g30', () => {
    expect(formatShortHours(210)).toBe('3g30')
    expect(formatShortHours(240)).toBe('4g00')
    expect(formatShortHours(135)).toBe('2g15')
    expect(formatShortHours(45)).toBe('0g45')
  })
})

describe('dayKeyOf', () => {
  it('đổi ngày sang T2..CN', () => {
    expect(dayKeyOf(now)).toBe('T5')
    expect(dayKeyOf('2026-10-18T10:00:00')).toBe('CN')
    expect(dayKeyOf('2026-10-19T00:00:00')).toBe('T2')
    expect(dayKeyOf('2026-10-17T23:59:00')).toBe('T7')
  })
})

describe('formatWhen', () => {
  it('chọn cách nói tự nhiên theo độ xa', () => {
    expect(formatWhen('2026-10-22T20:25:00', now)).toBe('5 phút trước')
    expect(formatWhen('2026-10-22T20:30:00', now)).toBe('Vừa xong')
    expect(formatWhen('2026-10-22T18:05:00', now)).toBe('Hôm nay 18:05')
    expect(formatWhen('2026-10-21T21:10:00', now)).toBe('Hôm qua 21:10')
    expect(formatWhen('2026-10-20T19:40:00', now)).toBe('T3 19:40')
    expect(formatWhen('2026-10-01T20:15:00', now)).toBe('01/10 20:15')
  })
  it('qua nửa đêm vẫn tính là "Hôm qua"', () => {
    expect(formatWhen('2026-10-21T23:50:00', '2026-10-22T00:10:00')).toBe('20 phút trước')
    expect(formatWhen('2026-10-21T20:00:00', '2026-10-22T00:10:00')).toBe('Hôm qua 20:00')
  })
})

describe('đồng hồ và ngày', () => {
  it('formatClock và formatDate', () => {
    expect(formatClock(now)).toBe('20:30')
    expect(formatClock('2026-10-22T07:05:00')).toBe('07:05')
    expect(formatDate(now)).toBe('22/10')
    expect(formatDate('2026-01-05T00:00:00')).toBe('05/01')
  })
  it('addMinutes giữ định dạng không có Z, cộng qua ngày', () => {
    expect(addMinutes(now, 15)).toBe('2026-10-22T20:45:00')
    expect(addMinutes(now, -35)).toBe('2026-10-22T19:55:00')
    expect(addMinutes(now, 4 * 60)).toBe('2026-10-23T00:30:00')
  })
  it('dateOf và shiftDays', () => {
    expect(dateOf(now)).toBe('2026-10-22')
    expect(shiftDays('2026-10-22', -6)).toBe('2026-10-16')
    expect(shiftDays('2026-10-01', -1)).toBe('2026-09-30')
  })
  it('minutesOfDay', () => {
    expect(minutesOfDay('21:00')).toBe(1260)
    expect(minutesOfDay('07:30')).toBe(450)
    expect(minutesOfDay('00:00')).toBe(0)
  })
})
