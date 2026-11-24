import { blockedCount, TOP_LIMIT, topApps, topDomains, usageByDay } from './selectors.ts'
import { REPORT_GROUPS } from './types.ts'
import type { AppState } from './types.ts'

/** Một ô CSV: có dấu phẩy, ngoặc kép hay xuống dòng thì bọc ngoặc kép (RFC 4180). */
function cell(value: string | number): string {
  const text = String(value)
  return /[",\r\n]/.test(text) ? `"${text.replace(/"/g, '""')}"` : text
}

function row(values: (string | number)[]): string {
  return values.map(cell).join(',')
}

/**
 * Báo cáo 7 hoặc 30 ngày ra CSV (đề F3.6): đúng những con số màn Báo cáo đang hiện, không thêm dữ liệu nào.
 * Có BOM UTF-8 để Excel mở đúng chữ tiếng Việt; dòng kết thúc CRLF theo RFC 4180.
 */
export function reportCsv(s: AppState, childId: string, range: 7 | 30): string {
  const child = s.children.find((c) => c.id === childId)
  const key = range === 7 ? '7d' : '30d'
  const days = usageByDay(s, childId, range)
  const lines = [
    row(['Báo cáo Giờ Xanh', child?.name ?? childId, `${range} ngày đến ${s.now.slice(0, 10)}`]),
    '',
    row(['Ngày', 'Tổng phút', ...REPORT_GROUPS.map((g) => `${g} (phút)`), 'Quota (phút)']),
    ...days.map((d) => row([d.date, d.minutes, ...REPORT_GROUPS.map((g) => d.byGroup[g]), d.quota])),
    '',
    row(['Ứng dụng dùng nhiều nhất', 'Phút']),
    ...topApps(s, childId, key, TOP_LIMIT).map((a) => row([a.name, a.minutes])),
    '',
    row(['Tên miền vào nhiều nhất', 'Phút']),
    ...topDomains(s, childId, key, TOP_LIMIT).map((d) => row([d.domain, d.minutes])),
    '',
    row(['Số lần bị chặn', blockedCount(s, childId, key)]),
  ]
  return '﻿' + lines.join('\r\n') + '\r\n'
}

/** Tên tệp không dấu, không khoảng trắng: "bao-cao-7-ngay-2026-10-22.csv". */
export function reportFileName(s: AppState, range: 7 | 30): string {
  return `bao-cao-${range}-ngay-${s.now.slice(0, 10)}.csv`
}
