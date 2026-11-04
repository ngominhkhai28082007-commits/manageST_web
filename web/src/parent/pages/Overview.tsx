import { Eye, Hourglass, Inbox, Monitor, Plus, Wifi } from 'lucide-react'
import type { LucideIcon } from 'lucide-react'
import { useState } from 'react'
import { Link } from 'react-router-dom'
import { QuotaRing } from '../../components/charts/QuotaRing.tsx'
import { WeekBars } from '../../components/charts/WeekBars.tsx'
import { Button } from '../../components/ui/Button.tsx'
import { Card } from '../../components/ui/Card.tsx'
import { Dialog } from '../../components/ui/Dialog.tsx'
import { EmptyState } from '../../components/ui/EmptyState.tsx'
import { ProgressBar } from '../../components/ui/ProgressBar.tsx'
import { getChildDashboard, isDeviceActive, pendingRequests, primaryDevice } from '../../data/selectors.ts'
import { useStore } from '../../data/useStore.ts'
import { cn } from '../../lib/cn.ts'
import { groupStyleOf } from '../../lib/appGroup.ts'
import { formatDuration, formatWhen } from '../../lib/time.ts'
import { Topbar } from '../Topbar.tsx'
import { RequestsCard } from './RequestsCard.tsx'
import { TransparencyPreview } from './TransparencyPreview.tsx'

const STAT_TONE = {
  blue: { box: 'bg-blue-soft', icon: 'text-blue-ink' },
  green: { box: 'bg-accent-soft', icon: 'text-accent' },
  yellow: { box: 'bg-yellow-soft', icon: 'text-yellow-ink' },
  pink: { box: 'bg-pink-soft', icon: 'text-pink-ink' },
} as const

function StatCard({
  tone,
  icon: Icon,
  label,
  value,
  sub,
}: {
  tone: keyof typeof STAT_TONE
  icon: LucideIcon
  label: string
  value: string
  sub: string
}) {
  return (
    <div className={cn('relative flex flex-col gap-0.5 rounded-card px-[18px] py-4', STAT_TONE[tone].box)}>
      <dt className="text-[13px] font-medium text-muted">{label}</dt>
      <span
        aria-hidden
        className={cn('absolute top-3 right-3 grid size-[34px] place-items-center rounded-[10px] bg-surface', STAT_TONE[tone].icon)}
      >
        <Icon className="size-[18px]" />
      </span>
      <dd className="mt-3 text-[28px] leading-tight font-bold tracking-tight tabular-nums">{value}</dd>
      <dd className="text-xs text-muted">{sub}</dd>
    </div>
  )
}

export default function Overview() {
  const { state } = useStore()
  const child = state.children.find((c) => c.id === state.selectedChildId) ?? state.children[0]

  if (!child) {
    return (
      <>
        <Topbar title="Tổng quan" />
        <Card>
          <EmptyState
            icon={Monitor}
            title="Chưa có trẻ nào"
            action={
              <Link
                to="/phu-huynh/them-thiet-bi"
                className="inline-flex h-11 items-center gap-2 rounded-control bg-primary px-[18px] text-sm font-semibold text-white transition-[background-color,transform] duration-150 ease-out-strong hover:bg-primary-hover active:scale-[0.97]"
              >
                <Plus className="size-[18px]" aria-hidden />
                Thêm thiết bị đầu tiên
              </Link>
            }
          >
            Thêm máy của trẻ để bắt đầu xem thời gian dùng và đặt quota.
          </EmptyState>
        </Card>
      </>
    )
  }
  return <ChildOverview childId={child.id} childName={child.name} />
}

function ChildOverview({ childId, childName }: { childId: string; childName: string }) {
  const { state } = useStore()
  const [previewOpen, setPreviewOpen] = useState(false)

  const dash = getChildDashboard(state, childId)
  const today = dash.last7.at(-1)
  const yesterday = dash.last7.at(-2)
  const diff = dash.used - (yesterday?.minutes ?? 0)

  const pending = pendingRequests(state, childId)
  const newest = pending.reduce<string | null>((latest, r) => (latest === null || r.createdAt > latest ? r.createdAt : latest), null)

  const devices = state.devices.filter((d) => d.childId === childId && isDeviceActive(d))
  const online = devices.filter((d) => d.status === 'online').length
  const lastSeen = primaryDevice(state, childId)?.lastSeen

  const apps = state.policies[childId]?.apps ?? []
  const topPeak = dash.topApps[0]?.minutes ?? 0

  return (
    <>
      <Topbar
        title="Tổng quan"
        actions={
          <Button icon={Eye} onClick={() => setPreviewOpen(true)}>
            Xem như trẻ
          </Button>
        }
      />

      <dl aria-label="Số liệu hôm nay" className="grid grid-cols-[repeat(auto-fit,minmax(min(210px,100%),1fr))] gap-4">
        <StatCard
          tone="blue"
          icon={Monitor}
          label="Đã dùng hôm nay"
          value={formatDuration(dash.used)}
          sub={diff === 0 ? 'Bằng hôm qua' : `${diff > 0 ? 'Nhiều' : 'Ít'} hơn hôm qua ${formatDuration(Math.abs(diff))}`}
        />
        <StatCard
          tone="green"
          icon={Hourglass}
          label="Còn lại hôm nay"
          value={dash.quota > 0 && dash.remaining === 0 ? 'Đã hết giờ' : formatDuration(dash.remaining)}
          sub={`Quota hôm nay: ${formatDuration(dash.quota)}`}
        />
        <StatCard
          tone="yellow"
          icon={Inbox}
          label="Yêu cầu chờ duyệt"
          value={String(pending.length)}
          sub={newest ? `Mới nhất: ${formatWhen(newest, state.now)}` : 'Không có yêu cầu mới'}
        />
        <StatCard
          tone="pink"
          icon={Wifi}
          label="Thiết bị trực tuyến"
          value={`${online} / ${devices.length}`}
          sub={lastSeen ? `Cập nhật ${formatWhen(lastSeen, state.now)}` : 'Chưa có thiết bị hoạt động'}
        />
      </dl>

      <div className="flex flex-wrap items-stretch gap-4">
        <div className="flex flex-[2_1_440px] flex-col [&>*]:flex-1">
          <RequestsCard childId={childId} />
        </div>
        <Card title="Quota hôm nay" className="flex-[1_1_300px]">
          <QuotaRing byGroup={today?.byGroup ?? { 'Trò chơi': 0, 'Học tập': 0, 'Giải trí': 0, Khác: 0 }} quota={dash.quota} />
          <p className="mt-3.5 text-[13px] text-muted">
            Đã dùng <b className="font-semibold text-ink">{formatDuration(dash.used)}</b> / quota {formatDuration(dash.quota)}
          </p>
        </Card>
      </div>

      <div className="flex flex-wrap items-stretch gap-4">
        <Card title="Thời gian dùng 7 ngày" className="flex-[1.15_1_440px]">
          <WeekBars days={dash.last7.map((d) => ({ label: d.label, minutes: d.minutes, quota: d.quota }))} />
        </Card>
        <Card
          title="Ứng dụng dùng nhiều nhất"
          className="flex flex-[1_1_380px] flex-col"
          action={
            <Link to="/phu-huynh/bao-cao" className="text-[13px] font-semibold text-primary underline underline-offset-4">
              Xem báo cáo đầy đủ
            </Link>
          }
        >
          {dash.topApps.length === 0 ? (
            <EmptyState icon={Monitor} title="Hôm nay chưa có dữ liệu">
              Khi {childName} dùng máy, các ứng dụng dùng nhiều nhất sẽ hiện ở đây.
            </EmptyState>
          ) : (
            <ol className="flex flex-col">
              {dash.topApps.map((app, i) => {
                const style = groupStyleOf(apps.find((a) => a.id === app.appId)?.group)
                return (
                  <li key={app.appId} className="flex items-center gap-2.5 py-2">
                    <span className="w-4 shrink-0 text-[13px] text-faint tabular-nums">{i + 1}</span>
                    <span className={cn('grid size-9 shrink-0 place-items-center rounded-control', style.tile)}>
                      <style.icon className="size-[18px]" aria-hidden />
                    </span>
                    <span className="w-[118px] shrink-0 truncate text-sm font-medium" title={app.name}>
                      {app.name}
                    </span>
                    <ProgressBar
                      className="flex-1"
                      label={`${app.name}: ${formatDuration(app.minutes)}`}
                      value={app.minutes}
                      max={topPeak}
                      tone={style.tone}
                      delayMs={i * 60}
                    />
                    <span className="w-[72px] shrink-0 text-right text-[13px] font-semibold tabular-nums">
                      {formatDuration(app.minutes)}
                    </span>
                  </li>
                )
              })}
            </ol>
          )}
        </Card>
      </div>

      <Dialog
        open={previewOpen}
        onClose={() => setPreviewOpen(false)}
        title={`Xem như ${childName}`}
        footer={<Button onClick={() => setPreviewOpen(false)}>Đóng</Button>}
      >
        <TransparencyPreview childName={childName} />
      </Dialog>
    </>
  )
}
