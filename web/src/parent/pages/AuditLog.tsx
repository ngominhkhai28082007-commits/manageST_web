import { ChevronLeft, ChevronRight, ScrollText } from 'lucide-react'
import { useEffect, useState } from 'react'
import { Button } from '../../components/ui/Button.tsx'
import { Card } from '../../components/ui/Card.tsx'
import { EmptyState } from '../../components/ui/EmptyState.tsx'
import { Segmented } from '../../components/ui/Segmented.tsx'
import { RETENTION_DAYS } from '../../content/policy.ts'
import { auditForChild } from '../../data/selectors.ts'
import type { AuditEntry } from '../../data/types.ts'
import { useStore } from '../../data/useStore.ts'
import { cn } from '../../lib/cn.ts'
import { addMinutes, formatClock, formatDate } from '../../lib/time.ts'
import { auditIcon } from '../auditIcon.ts'
import { Topbar } from '../Topbar.tsx'

type Who = 'all' | AuditEntry['actor']
const PAGE_SIZE = 10
const RANGES = [7, 30, RETENTION_DAYS]
const ROW_GRID = 'grid min-w-[720px] grid-cols-[110px_150px_minmax(0,1.3fr)_minmax(0,1.4fr)_120px] items-center gap-3'

/** Nhật ký truy cập: ai đã làm gì với dữ liệu của trẻ. Mở màn này cũng được ghi lại (trẻ thấy trong Màn hình minh bạch). */
export default function AuditLog() {
  const { state } = useStore()
  const child = state.children.find((c) => c.id === state.selectedChildId) ?? state.children[0]
  if (!child) {
    return (
      <>
        <Topbar title="Nhật ký truy cập" />
        <Card>
          <EmptyState icon={ScrollText} title="Chưa có trẻ nào">
            Nhật ký sẽ có khi bạn thêm thiết bị cho trẻ.
          </EmptyState>
        </Card>
      </>
    )
  }
  return <ChildLog key={child.id} childId={child.id} childName={child.name} />
}

function ChildLog({ childId, childName }: { childId: string; childName: string }) {
  const { state, dispatch } = useStore()
  const [who, setWho] = useState<Who>('all')
  const [days, setDays] = useState(30)
  const [page, setPage] = useState(1)

  useEffect(() => {
    dispatch({ type: 'logView', childId, what: 'Nhật ký truy cập' })
  }, [dispatch, childId])

  const since = addMinutes(state.now, -days * 24 * 60)
  const rows = auditForChild(state, childId).filter((e) => e.at >= since && (who === 'all' || e.actor === who))
  const pages = Math.max(1, Math.ceil(rows.length / PAGE_SIZE))
  const current = Math.min(page, pages)
  const shown = rows.slice((current - 1) * PAGE_SIZE, current * PAGE_SIZE)

  return (
    <>
      <Topbar title="Nhật ký truy cập" />
      <Card>
        <div className="mb-4 flex flex-wrap items-center justify-between gap-3">
          <Segmented
            variant="pills"
            aria-label="Lọc theo người thực hiện"
            value={who}
            onChange={(v) => {
              setWho(v)
              setPage(1)
            }}
            options={[
              { value: 'all', label: 'Tất cả' },
              { value: 'parent', label: 'Phụ huynh' },
              { value: 'child', label: childName },
              { value: 'system', label: 'Hệ thống' },
            ]}
          />
          <select
            aria-label="Khoảng thời gian"
            value={days}
            onChange={(e) => {
              setDays(Number(e.target.value))
              setPage(1)
            }}
            className="h-11 rounded-control border border-axis bg-surface px-3.5 text-sm font-semibold"
          >
            {RANGES.map((d) => (
              <option key={d} value={d}>
                {d} ngày qua
              </option>
            ))}
          </select>
        </div>

        {rows.length === 0 ? (
          <EmptyState icon={ScrollText} title="Không có dòng nhật ký nào">
            Thử đổi bộ lọc hoặc chọn khoảng thời gian dài hơn.
          </EmptyState>
        ) : (
          <div role="table" aria-label="Nhật ký truy cập" className="relative max-lg:overflow-x-auto">
            <div role="row" className={cn(ROW_GRID, 'pb-2 text-xs font-semibold text-faint')}>
              <span role="columnheader">Thời gian</span>
              <span role="columnheader">Ai</span>
              <span role="columnheader">Hành động</span>
              <span role="columnheader">Chi tiết</span>
              <span role="columnheader">IP</span>
            </div>
            {shown.map((e) => {
              const { icon: Icon, tile } = auditIcon(e.action)
              return (
                <div key={e.id} role="row" className={cn(ROW_GRID, 'border-t border-line py-2.5 text-sm')}>
                  <span role="cell" className="text-[13px] text-muted tabular-nums">
                    {formatDate(e.at)} {formatClock(e.at)}
                  </span>
                  <span role="cell">
                    <span
                      className={cn(
                        'inline-flex h-[26px] items-center rounded-full px-2.5 text-xs font-semibold',
                        e.actor === 'parent' && 'bg-blue-soft text-blue-ink',
                        e.actor === 'child' && 'bg-pink-soft text-pink-ink',
                        e.actor === 'system' && 'border border-dashed border-axis bg-gray-soft text-muted',
                      )}
                    >
                      {e.actor === 'parent' ? 'Phụ huynh' : e.actor === 'child' ? childName : 'Hệ thống'}
                    </span>
                  </span>
                  <span role="cell" className="flex min-w-0 items-center gap-2.5 font-medium">
                    <span className={cn('grid size-8 shrink-0 place-items-center rounded-lg', tile)}>
                      <Icon className="size-4" aria-hidden />
                    </span>
                    <span className="truncate">{e.action}</span>
                  </span>
                  <span role="cell" className={cn('truncate', e.detail === '—' ? 'text-faint' : 'text-muted')} title={e.detail}>
                    {e.detail}
                  </span>
                  <span role="cell" className={cn('truncate text-[13px] tabular-nums', e.ip ? 'text-muted' : 'text-faint')} title={e.ip ? `Địa chỉ IP của phụ huynh: ${e.ip}` : undefined}>
                    {e.ip ?? '—'}
                  </span>
                </div>
              )
            })}
          </div>
        )}

        {rows.length > PAGE_SIZE && (
          <nav aria-label="Phân trang" className="mt-3 flex items-center justify-between border-t border-line pt-3.5">
            <span className="text-[13px] text-muted tabular-nums">
              Trang {current} / {pages} · {rows.length} dòng
            </span>
            <div className="flex gap-2">
              <Button size="sm" icon={ChevronLeft} disabled={current <= 1} onClick={() => setPage(current - 1)}>
                Trước
              </Button>
              <Button size="sm" disabled={current >= pages} onClick={() => setPage(current + 1)}>
                Sau
                <ChevronRight className="size-4" aria-hidden />
              </Button>
            </div>
          </nav>
        )}
      </Card>
    </>
  )
}
