import { Ban, Eye, Hourglass, Inbox, Monitor, Plus, Wifi } from 'lucide-react'
import { useState } from 'react'
import { Link } from 'react-router-dom'
import { AppUsageList } from '../../components/AppUsageList.tsx'
import { StatCard } from '../../components/StatCard.tsx'
import { QuotaRing } from '../../components/charts/QuotaRing.tsx'
import { WeekBars } from '../../components/charts/WeekBars.tsx'
import { Button } from '../../components/ui/Button.tsx'
import { Card } from '../../components/ui/Card.tsx'
import { Dialog } from '../../components/ui/Dialog.tsx'
import { EmptyState } from '../../components/ui/EmptyState.tsx'
import { getChildDashboard, isDeviceActive, pendingRequests, primaryDevice } from '../../data/selectors.ts'
import { useStore } from '../../data/useStore.ts'
import { formatDuration, formatWhen } from '../../lib/time.ts'
import { Topbar } from '../Topbar.tsx'
import { RequestsCard } from './RequestsCard.tsx'
import { TransparencyPreview } from './TransparencyPreview.tsx'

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
          subHidden
          icon={Monitor}
          label="Đã dùng hôm nay"
          value={formatDuration(dash.used)}
          sub={diff === 0 ? 'Bằng hôm qua' : `${diff > 0 ? 'Nhiều' : 'Ít'} hơn hôm qua ${formatDuration(Math.abs(diff))}`}
        />
        <StatCard
          tone="green"
          subHidden
          icon={Hourglass}
          label="Còn lại hôm nay"
          value={dash.quota > 0 && dash.remaining === 0 ? 'Đã hết giờ' : formatDuration(dash.remaining)}
          sub={`Quota hôm nay: ${formatDuration(dash.quota)}`}
        />
        <StatCard
          tone="yellow"
          subHidden
          icon={Inbox}
          label="Yêu cầu chờ duyệt"
          value={String(pending.length)}
          sub={newest ? `Mới nhất: ${formatWhen(newest, state.now)}` : 'Không có yêu cầu mới'}
        />
        <StatCard
          tone="pink"
          subHidden
          icon={Wifi}
          label="Thiết bị trực tuyến"
          value={`${online} / ${devices.length}`}
          sub={lastSeen ? `Cập nhật ${formatWhen(lastSeen, state.now)}` : 'Chưa có thiết bị hoạt động'}
        />
        <StatCard
          tone="red"
          subHidden
          icon={Ban}
          label="Bị chặn hôm nay"
          value={`${dash.blockedToday} lần`}
          sub={`7 ngày qua: ${dash.blocked7d} lần`}
        />
      </dl>

      <div className="flex flex-wrap items-stretch gap-4">
        <div className="flex min-w-0 flex-[2_1_440px] flex-col [&>*]:flex-1">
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
            <AppUsageList apps={dash.topApps} entries={apps} />
          )}
        </Card>
      </div>

      <Dialog
        open={previewOpen}
        onClose={() => setPreviewOpen(false)}
        title={`Xem như ${childName}`}
        wide
        footer={<Button onClick={() => setPreviewOpen(false)}>Đóng</Button>}
      >
        <TransparencyPreview childId={childId} />
      </Dialog>
    </>
  )
}
