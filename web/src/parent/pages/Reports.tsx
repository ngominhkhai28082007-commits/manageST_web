import { Ban, CalendarDays, ChartColumn, Clock, Download, Inbox, Printer, TrendingUp } from 'lucide-react'
import { useEffect, useState } from 'react'
import type { ReactNode } from 'react'
import { GroupDonut } from '../../components/charts/GroupDonut.tsx'
import { StackedTubes } from '../../components/charts/StackedTubes.tsx'
import { AppUsageList } from '../../components/AppUsageList.tsx'
import { DomainList } from '../../components/DomainList.tsx'
import { StatCard } from '../../components/StatCard.tsx'
import { Badge } from '../../components/ui/Badge.tsx'
import { Button } from '../../components/ui/Button.tsx'
import type { BadgeTone } from '../../components/ui/Badge.tsx'
import { Card } from '../../components/ui/Card.tsx'
import { LinkButton } from '../../components/ui/LinkButton.tsx'
import { Segmented } from '../../components/ui/Segmented.tsx'
import { blockedCount, periodComparison, TOP_LIMIT, topApps, topDomains, usageByDay } from '../../data/selectors.ts'
import { reportCsv, reportFileName } from '../../data/reportCsv.ts'
import { REPORT_GROUPS } from '../../data/types.ts'
import type { ChildRequest, ReportGroup } from '../../data/types.ts'
import { useStore } from '../../data/useStore.ts'
import { dateOf, formatDuration, formatShortHours, formatWhen, shiftDays } from '../../lib/time.ts'
import { Topbar } from '../Topbar.tsx'

type Range = 7 | 30

const STATUS: Partial<Record<ChildRequest['status'], { tone: BadgeTone; label: string }>> = {
  pending: { tone: 'warning', label: 'Đang chờ' },
  approved: { tone: 'accent', label: 'Đã duyệt' },
  rejected: { tone: 'danger', label: 'Từ chối' },
  cancelled: { tone: 'neutral', label: 'Đã hủy' },
}

/** Màn Báo cáo. Mỗi lần mở (hoặc đổi 7/30 ngày) ghi một dòng "Xem báo cáo" để trẻ thấy trong Màn hình minh bạch. */
export default function Reports() {
  const { state } = useStore()
  const child = state.children.find((c) => c.id === state.selectedChildId) ?? state.children[0]
  const [range, setRange] = useState<Range>(7)

  const picker = (
    <Segmented
      aria-label="Khoảng thời gian"
      value={range}
      onChange={setRange}
      options={[
        { value: 7, label: '7 ngày' },
        { value: 30, label: '30 ngày' },
      ]}
    />
  )

  if (!child) {
    return (
      <>
        <Topbar title="Báo cáo" />
        <Card>
          <div className="py-10 text-center text-sm text-muted">Chưa có trẻ nào để báo cáo. Thêm thiết bị trước nhé.</div>
        </Card>
      </>
    )
  }
  return <ChildReport key={child.id} childId={child.id} range={range} picker={picker} />
}

function ChildReport({ childId, range, picker }: { childId: string; range: Range; picker: ReactNode }) {
  const { state, dispatch } = useStore()
  const child = state.children.find((c) => c.id === childId)!

  // Ghi nhật ký xem: trẻ có quyền biết phụ huynh đã xem dữ liệu của mình. Xem lặp trong 1 phút chỉ ghi một lần (reducer lo).
  useEffect(() => {
    dispatch({ type: 'logView', childId, what: 'Báo cáo', range })
  }, [dispatch, childId, range])

  const days = usageByDay(state, childId, range)
  const { total, previous } = periodComparison(state, childId, range)
  const entries = state.policies[childId]?.apps ?? []
  const apps = topApps(state, childId, range === 7 ? '7d' : '30d', TOP_LIMIT)
  const domains = topDomains(state, childId, range === 7 ? '7d' : '30d', TOP_LIMIT)
  const blocked = blockedCount(state, childId, range === 7 ? '7d' : '30d')

  const empty = days.every((d) => d.minutes === 0)
  if (empty) return <EmptyReport childName={child.name} picker={picker} childId={childId} />

  const avg = Math.round(total / range)
  const peak = days.reduce((best, d) => (d.minutes > best.minutes ? d : best), days[0]!)
  const byGroup = Object.fromEntries(REPORT_GROUPS.map((g) => [g, days.reduce((sum, d) => sum + d.byGroup[g], 0)])) as Record<ReportGroup, number>

  const since = shiftDays(dateOf(state.now), -(range - 1))
  const requests = state.requests
    .filter((r) => r.childId === childId && r.kind === 'time' && dateOf(r.createdAt) >= since)
    .toSorted((a, b) => b.createdAt.localeCompare(a.createdAt))
  const approved = requests.filter((r) => r.status === 'approved').length
  const rejected = requests.filter((r) => r.status === 'rejected').length

  // Tải về: CSV dựng từ đúng số liệu đang hiện; PDF bằng lệnh in của trình duyệt (chọn "Lưu thành PDF"). Mỗi lần đều ghi nhật ký.
  const downloadCsv = () => {
    const url = URL.createObjectURL(new Blob([reportCsv(state, childId, range)], { type: 'text/csv;charset=utf-8' }))
    const link = Object.assign(document.createElement('a'), { href: url, download: reportFileName(state, range) })
    link.click()
    URL.revokeObjectURL(url)
    dispatch({ type: 'exportReport', childId, range, format: 'csv' })
  }
  const printPdf = () => {
    dispatch({ type: 'exportReport', childId, range, format: 'pdf' })
    window.print()
  }
  const exportButtons = (
    <div className="flex gap-2 print:hidden">
      <Button size="sm" icon={Download} onClick={downloadCsv}>
        Tải CSV
      </Button>
      <Button size="sm" icon={Printer} onClick={printPdf}>
        In / PDF
      </Button>
    </div>
  )

  const diff = total - previous
  const trend =
    previous === 0
      ? 'Chưa có kỳ trước để so sánh'
      : diff === 0
        ? `Bằng ${range === 7 ? 'tuần' : 'tháng'} trước`
        : `${diff < 0 ? 'Ít' : 'Nhiều'} hơn ${range === 7 ? 'tuần' : 'tháng'} trước ${formatDuration(Math.abs(Math.round(diff / range)))}`

  return (
    <>
      <Topbar title="Báo cáo" actions={<>{exportButtons}{picker}</>} />
      <p className="hidden text-sm text-muted print:block">
        {child.name} · {range} ngày, đến {state.now.slice(8, 10)}/{state.now.slice(5, 7)}/{state.now.slice(0, 4)} · in từ Giờ Xanh
      </p>

      <dl aria-label={`Tóm tắt ${range} ngày`} className="grid grid-cols-[repeat(auto-fit,minmax(min(210px,100%),1fr))] gap-4">
        <StatCard tone="blue" icon={Clock} label="Tổng thời gian" value={formatDuration(total)} sub={`${range} ngày qua`} />
        <StatCard tone="green" icon={TrendingUp} label="Trung bình mỗi ngày" value={formatDuration(avg)} sub={trend} />
        <StatCard
          tone="yellow"
          icon={CalendarDays}
          label="Ngày dùng nhiều nhất"
          value={`${peak.label === 'Hôm nay' ? 'Hôm nay' : peak.label} · ${formatShortHours(peak.minutes)}`}
          sub={peak.quota > 0 ? `Quota ngày đó: ${formatDuration(peak.quota)}` : 'Chưa đặt quota'}
        />
        <StatCard tone="pink" icon={Inbox} label="Yêu cầu xin thêm giờ" value={String(requests.length)} sub={`Duyệt ${approved} · Từ chối ${rejected}`} />
        <StatCard tone="red" icon={Ban} label="Số lần bị chặn" value={`${blocked} lần`} sub={`${range} ngày qua`} />
      </dl>

      <div className="flex flex-wrap items-stretch gap-4">
        <Card title="Thời gian dùng theo ngày" className="flex-[1.75_1_540px]">
          <StackedTubes days={days.map((d) => ({ label: d.label, byGroup: d.byGroup, quota: d.quota }))} />
        </Card>
        <Card title="Theo nhóm ứng dụng" className="flex-[1_1_320px]">
          <GroupDonut byGroup={byGroup} caption={`${range} ngày qua`} />
          <ul className="mt-4 flex flex-col gap-2.5">
            {REPORT_GROUPS.map((g) => (
              <li key={g} className="flex items-center justify-between text-sm">
                <span className="text-muted">{g}</span>
                <b className="tabular-nums">
                  {formatDuration(byGroup[g])} · {total > 0 ? Math.round((byGroup[g] / total) * 100) : 0}%
                </b>
              </li>
            ))}
          </ul>
        </Card>
      </div>

      <div className="flex flex-wrap items-stretch gap-4">
        <Card title="Ứng dụng dùng nhiều nhất" className="flex-[1_1_380px]">
          <AppUsageList apps={apps} entries={entries} />
        </Card>
        <div className="flex min-w-0 flex-[1_1_380px] flex-col gap-4">
          <Card title="Tên miền vào nhiều nhất">
            {domains.length === 0 ? <p className="py-3 text-sm text-muted">Chưa có tên miền nào.</p> : <DomainList domains={domains} />}
          </Card>
          <Card title="Yêu cầu xin thêm giờ" className="flex-1">
            {requests.length === 0 ? (
              <p className="py-3 text-sm text-muted">Không có yêu cầu nào trong {range} ngày qua.</p>
            ) : (
              <ul>
                {requests.map((r) => {
                  const status = STATUS[r.status]
                  return (
                    <li key={r.id} className="flex items-center gap-3 border-t border-line py-2.5 text-sm first:border-t-0">
                      <span className="w-[96px] shrink-0 text-[13px] text-faint">{formatWhen(r.createdAt, state.now)}</span>
                      <span className="min-w-0 flex-1 truncate">
                        {formatDuration(r.minutes ?? 0)}
                        {r.reason ? ` · ${r.reason}` : ''}
                      </span>
                      {status && <Badge tone={status.tone}>{status.label}</Badge>}
                    </li>
                  )
                })}
              </ul>
            )}
          </Card>
        </div>
      </div>
    </>
  )
}

/** Báo cáo trống: nói rõ vì sao có thể trống thay vì để một khoảng trắng khó hiểu. */
function EmptyReport({ childName, childId, picker }: { childName: string; childId: string; picker: ReactNode }) {
  const { state } = useStore()
  const devices = state.devices.filter((d) => d.childId === childId)
  const deleted = state.deletions.some((d) => d.childId === childId)
  const offline = devices.find((d) => d.status === 'offline')

  const reasons = [
    { tone: 'bg-blue', text: devices.some((d) => d.status === 'pending') ? 'Máy vừa được ghép nối, chưa có dữ liệu. (đúng với trường hợp này)' : 'Máy vừa được ghép nối, chưa có dữ liệu.' },
    { tone: 'bg-yellow', text: offline ? `${offline.name} đang offline, online lần cuối ${formatWhen(offline.lastSeen, state.now)}. (đúng với trường hợp này)` : `Máy của ${childName} đang offline.` },
    { tone: 'bg-orange', text: deleted ? `Phụ huynh vừa xóa toàn bộ dữ liệu của ${childName}. (đúng với trường hợp này)` : `Phụ huynh vừa xóa toàn bộ dữ liệu của ${childName}.` },
    { tone: 'bg-pink', text: 'Đã thu hồi đồng thuận và dữ liệu cũ quá 90 ngày nên đã tự xóa.' },
  ]

  return (
    <>
      <Topbar title="Báo cáo" actions={picker} />
      <Card className="flex min-h-[560px] flex-col items-center justify-center gap-3.5 px-6 py-12 text-center">
        <span className="grid size-[108px] place-items-center rounded-full border-[3px] border-dashed border-axis bg-canvas text-faint">
          <ChartColumn className="size-14" aria-hidden />
        </span>
        <h2 className="mt-2.5 text-[28px] font-bold tracking-tight">Chưa có dữ liệu để báo cáo</h2>
        <p className="text-[15px] text-muted">Số liệu sẽ xuất hiện sau khi máy của {childName} đồng bộ dữ liệu.</p>
        <div className="mt-2.5 w-full max-w-[480px] rounded-card border-2 border-dashed border-axis bg-gray-soft px-[22px] py-[18px] text-left">
          <b className="text-sm">Vì sao báo cáo có thể trống?</b>
          <ul className="mt-1.5 flex flex-col">
            {reasons.map((r) => (
              <li key={r.text} className="flex items-start gap-2.5 py-1 text-sm text-muted">
                <i className={`mt-[7px] size-2 shrink-0 rounded-full ${r.tone}`} aria-hidden />
                {r.text}
              </li>
            ))}
          </ul>
        </div>
        <LinkButton to="/phu-huynh/tre-em" variant="primary" className="mt-3">
          Xem trạng thái thiết bị
        </LinkButton>
      </Card>
    </>
  )
}
