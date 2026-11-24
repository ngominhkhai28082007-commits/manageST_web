import { Monitor, ShieldCheck } from 'lucide-react'
import { useState } from 'react'
import { GroupBar } from '../../components/charts/GroupBar.tsx'
import { QuotaRing } from '../../components/charts/QuotaRing.tsx'
import { StackedTubes } from '../../components/charts/StackedTubes.tsx'
import { AppUsageList } from '../../components/AppUsageList.tsx'
import { DomainList } from '../../components/DomainList.tsx'
import { Badge } from '../../components/ui/Badge.tsx'
import type { BadgeTone } from '../../components/ui/Badge.tsx'
import { Card } from '../../components/ui/Card.tsx'
import { EmptyState } from '../../components/ui/EmptyState.tsx'
import { Segmented } from '../../components/ui/Segmented.tsx'
import { getChildDashboard } from '../../data/selectors.ts'
import { REPORT_GROUPS } from '../../data/types.ts'
import type { ChildRequest, ReportGroup } from '../../data/types.ts'
import { useStore } from '../../data/useStore.ts'
import { formatDuration, formatWhen } from '../../lib/time.ts'
import { describeParentAction } from '../parentActionText.ts'

type Range = 'today' | '7d' | '30d'

const STATUS: Partial<Record<ChildRequest['status'], { tone: BadgeTone; label: string }>> = {
  pending: { tone: 'warning', label: 'Đang chờ' },
  approved: { tone: 'accent', label: 'Đã duyệt' },
  rejected: { tone: 'danger', label: 'Chưa đồng ý' },
  cancelled: { tone: 'neutral', label: 'Đã hủy' },
}

/** Số lần phụ huynh xem được liệt kê tối đa. Còn nhiều hơn thì ghi "và N lần khác" để trẻ biết vẫn còn. */
const MAX_VIEWS = 6

type Props = {
  childId: string
  /** Có thì hiện liên kết "Chính sách và quyền của bạn" (mở cửa sổ Chính sách). */
  onOpenPolicy?: () => void
}

/**
 * Màn hình minh bạch. Mọi con số ở đây lấy từ getChildDashboard, cùng hàm mà Tổng quan của phụ huynh gọi,
 * nên trẻ luôn thấy đúng những gì phụ huynh thấy (Quy định 4).
 */
export function TransparencyView({ childId, onOpenPolicy }: Props) {
  const { state } = useStore()
  const [range, setRange] = useState<Range>('today')

  const dash = getChildDashboard(state, childId)
  const entries = state.policies[childId]?.apps ?? []
  const today = dash.last7.at(-1)
  const period = range === '30d' ? dash.last30 : dash.last7
  const weekByGroup = Object.fromEntries(
    REPORT_GROUPS.map((g) => [g, period.reduce((sum, d) => sum + d.byGroup[g], 0)]),
  ) as Record<ReportGroup, number>
  const weekTotal = REPORT_GROUPS.reduce((sum, g) => sum + weekByGroup[g], 0)
  const weekQuota = period.reduce((sum, d) => sum + d.quota, 0)

  const apps = range === 'today' ? dash.topApps : range === '7d' ? dash.topApps7d : dash.topApps30d
  const domains = range === 'today' ? dash.topDomains : range === '7d' ? dash.topDomains7d : dash.topDomains30d
  const when = range === 'today' ? 'hôm nay' : range === '7d' ? 'trong 7 ngày' : 'trong 30 ngày'
  const requests = dash.requests.toSorted((a, b) => b.createdAt.localeCompare(a.createdAt)).slice(0, 5)
  const views = dash.parentViews

  return (
    <div className="flex flex-col gap-4 text-ink">
      <div className="flex flex-wrap items-start justify-between gap-3">
        <div>
          <h2 className="text-[26px] font-bold tracking-tight">Những gì bố mẹ đang xem về bạn</h2>
          <p className="mt-1 text-[13px] text-muted">
            Đây là đúng dữ liệu bố mẹ thấy trên dashboard.{' '}
            {dash.lastSyncLabel ? `Cập nhật lúc ${dash.lastSyncLabel}.` : 'Máy này chưa gửi dữ liệu nào.'}
          </p>
        </div>
        <Segmented
          aria-label="Khoảng thời gian"
          value={range}
          onChange={setRange}
          options={[
            { value: 'today', label: 'Hôm nay' },
            { value: '7d', label: '7 ngày' },
            { value: '30d', label: '30 ngày' },
          ]}
        />
      </div>

      <div className="grid grid-cols-2 items-stretch gap-4">
        <div className="flex flex-col gap-4">
          {range === 'today' ? (
            <Card title="Thời gian dùng máy">
              <p className="text-[28px] leading-tight font-bold tracking-tight tabular-nums">{formatDuration(dash.used)}</p>
              <p className="mb-3 text-[13px] text-muted">
                Quota {formatDuration(dash.quota)} · Bị chặn {dash.blockedToday} lần hôm nay
              </p>
              <QuotaRing byGroup={today?.byGroup ?? weekByGroup} quota={dash.quota} />
            </Card>
          ) : (
            <Card title={`Thời gian dùng ${range === '30d' ? 30 : 7} ngày`}>
              <p className="mb-3 text-[13px] text-muted">Bị chặn {range === '30d' ? dash.blocked30d : dash.blocked7d} lần {when}</p>
              <StackedTubes days={period.map((d) => ({ label: d.label, byGroup: d.byGroup, quota: d.quota }))} />
            </Card>
          )}
          <Card title={`Ứng dụng đã mở ${when}`} className="flex-1">
            {apps.length === 0 ? (
              <EmptyState icon={Monitor} title="Chưa có dữ liệu">
                Khi bạn dùng máy, các ứng dụng bạn mở sẽ hiện ở đây.
              </EmptyState>
            ) : (
              <AppUsageList apps={apps} entries={entries} />
            )}
          </Card>
        </div>

        <div className="flex flex-col gap-4">
          {range !== 'today' && (
            <Card title="Tỉ lệ theo nhóm">
              <GroupBar byGroup={weekByGroup} total={weekQuota || weekTotal} />
              <p className="mt-3 text-[13px] text-muted">
                Tổng cộng <b className="font-semibold text-ink">{formatDuration(weekTotal)}</b> {range === '30d' ? 'trong 30 ngày' : 'trong 7 ngày'}.
              </p>
            </Card>
          )}
          <Card title={`Tên miền đã vào ${when}`}>
            {domains.length === 0 ? (
              <p className="py-4 text-sm text-muted">Chưa có tên miền nào.</p>
            ) : (
              <DomainList domains={domains} />
            )}
          </Card>
          <Card title="Yêu cầu của bạn" className="flex-1">
            {requests.length === 0 ? (
              <p className="py-4 text-sm text-muted">Bạn chưa gửi yêu cầu nào.</p>
            ) : (
              <ul>
                {requests.map((r) => {
                  const status = STATUS[r.status]
                  return (
                    <li key={r.id} className="flex items-center gap-3 border-t border-line py-2.5 text-sm first:border-t-0">
                      <span className="w-[88px] shrink-0 text-[13px] text-faint">{formatWhen(r.createdAt, state.now)}</span>
                      <span className="min-w-0 flex-1 truncate">{describeRequest(r, entries)}</span>
                      {status && <Badge tone={status.tone}>{status.label}</Badge>}
                    </li>
                  )
                })}
              </ul>
            )}
          </Card>
        </div>
      </div>

      <Card title="Bố mẹ đã xem dữ liệu của bạn">
        {views.length === 0 ? (
          <p className="py-2 text-sm text-muted">Bố mẹ chưa xem dữ liệu nào của bạn.</p>
        ) : (
          <ul>
            {views.slice(0, MAX_VIEWS).map((entry) => {
              const view = describeParentAction(entry)
              return (
                <li key={entry.id} className="flex items-center gap-3 border-t border-line py-2 text-sm first:border-t-0">
                  <span className={`grid size-8 shrink-0 place-items-center rounded-lg ${view.tile}`}>
                    <view.icon className="size-4" aria-hidden />
                  </span>
                  <span className="w-[110px] shrink-0 text-[13px] text-faint">{formatWhen(entry.at, state.now)}</span>
                  <span className="min-w-0 flex-1">
                    {view.text}
                    {view.detail && <span className="text-muted"> · {view.detail}</span>}
                  </span>
                </li>
              )
            })}
          </ul>
        )}
        {views.length > MAX_VIEWS && <p className="mt-2 text-[13px] text-muted">…và {views.length - MAX_VIEWS} lần khác trước đó.</p>}
      </Card>

      {onOpenPolicy && (
        <button
          type="button"
          onClick={onOpenPolicy}
          className="inline-flex items-center gap-2 self-start rounded-md text-[13px] font-semibold text-primary underline underline-offset-4"
        >
          <ShieldCheck className="size-4" aria-hidden />
          Chính sách và quyền của bạn
        </button>
      )}
    </div>
  )
}

function describeRequest(r: ChildRequest, entries: { id: string; name: string }[]): string {
  if (r.kind === 'time') return `${r.minutes ?? 0} phút${r.reason ? ` · ${r.reason}` : ''}`
  if (r.kind === 'app') return `Mở ${entries.find((a) => a.id === r.appId)?.name ?? 'ứng dụng'} ${r.minutes ?? 0} phút`
  if (r.kind === 'site') return `Mở trang ${r.domain ?? ''}`
  return 'Thu hồi đồng thuận'
}
