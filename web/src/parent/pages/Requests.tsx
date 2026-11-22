import { CircleCheck, Inbox } from 'lucide-react'
import { useState } from 'react'
import { Button } from '../../components/ui/Button.tsx'
import { Card } from '../../components/ui/Card.tsx'
import { EmptyState } from '../../components/ui/EmptyState.tsx'
import { Segmented } from '../../components/ui/Segmented.tsx'
import { handledRequests, pendingRequests } from '../../data/selectors.ts'
import type { RequestKind } from '../../data/types.ts'
import { useStore } from '../../data/useStore.ts'
import { Topbar } from '../Topbar.tsx'
import { MissionsCard } from './MissionsCard.tsx'
import { HandledRequestCard, PendingRequestCard } from './RequestCard.tsx'

type Tab = 'pending' | 'handled'
type Filter = 'all' | RequestKind

const FILTERS: { value: Filter; label: string }[] = [
  { value: 'all', label: 'Tất cả' },
  { value: 'time', label: 'Xin thêm giờ' },
  { value: 'app', label: 'Xin mở ứng dụng' },
  { value: 'site', label: 'Xin mở trang web' },
  { value: 'revoke', label: 'Thu hồi đồng thuận' },
]

/** Màn Yêu cầu: gom yêu cầu của mọi trẻ để phụ huynh xử lý một chỗ. Tab "Đang chờ" và "Đã xử lý", lọc theo loại. */
export default function Requests() {
  const { state } = useStore()
  const [tab, setTab] = useState<Tab>('pending')
  const [filter, setFilter] = useState<Filter>('all')
  const [notice, setNotice] = useState<string | null>(null)

  const pendingAll = pendingRequests(state)
  const source = tab === 'pending' ? pendingAll : handledRequests(state)
  const rows = source.filter((r) => filter === 'all' || r.kind === filter)

  return (
    <>
      <Topbar title="Yêu cầu" />

      <div className="flex flex-wrap items-center justify-between gap-3">
        <Segmented
          aria-label="Trạng thái yêu cầu"
          value={tab}
          onChange={(t) => {
            setTab(t)
            setNotice(null)
          }}
          options={[
            { value: 'pending', label: `Đang chờ (${pendingAll.length})` },
            { value: 'handled', label: 'Đã xử lý' },
          ]}
        />
        <Segmented variant="pills" aria-label="Loại yêu cầu" value={filter} onChange={setFilter} options={FILTERS} />
      </div>

      {notice && (
        <p role="status" className="flex flex-wrap items-center gap-3 rounded-control bg-accent-soft px-4 py-3 text-sm font-medium text-accent">
          <CircleCheck className="size-[18px] shrink-0" aria-hidden />
          <span className="flex-1">{notice}</span>
          {tab === 'pending' && (
            <Button size="sm" onClick={() => { setTab('handled'); setNotice(null) }}>
              Xem tiến trình
            </Button>
          )}
        </p>
      )}

      {rows.length === 0 ? (
        <Card>
          <EmptyState icon={tab === 'pending' ? CircleCheck : Inbox} title={tab === 'pending' ? 'Không có yêu cầu nào đang chờ' : 'Chưa có yêu cầu nào đã xử lý'}>
            {filter === 'all'
              ? 'Khi trẻ gửi yêu cầu, bạn sẽ thấy ở đây.'
              : 'Không có yêu cầu thuộc loại này. Chọn "Tất cả" để xem mọi loại.'}
          </EmptyState>
        </Card>
      ) : (
        <ul className="flex flex-col gap-3">
          {rows.map((r) => (
            <li key={r.id}>
              {tab === 'pending' ? <PendingRequestCard request={r} onDone={setNotice} /> : <HandledRequestCard request={r} />}
            </li>
          ))}
        </ul>
      )}

      <MissionsCard />
    </>
  )
}
