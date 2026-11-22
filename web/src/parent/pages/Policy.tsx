import { Check, Dot, X } from 'lucide-react'
import { useEffect, useState } from 'react'
import type { ReactNode } from 'react'
import { Button } from '../../components/ui/Button.tsx'
import { Card } from '../../components/ui/Card.tsx'
import { Dialog } from '../../components/ui/Dialog.tsx'
import {
  CHILD_RIGHTS_FOR_PARENT,
  COLLECTED,
  COLLECTED_NOTE,
  NOT_COLLECTED,
  POLICY_UPDATED,
  POLICY_VERSION,
  STOP_FOR_PARENT,
  STORAGE_LINES,
  WHO_SEES,
} from '../../content/policy.ts'
import { isDeviceActive } from '../../data/selectors.ts'
import type { Device } from '../../data/types.ts'
import { useStore } from '../../data/useStore.ts'
import { cn } from '../../lib/cn.ts'
import { formatClock, formatDate } from '../../lib/time.ts'
import { Topbar } from '../Topbar.tsx'

const SECTIONS = [
  { id: 'thu-thap', title: '1. Dữ liệu thu thập' },
  { id: 'khong-thu-thap', title: '2. Dữ liệu không thu thập' },
  { id: 'ai-xem', title: '3. Ai xem được' },
  { id: 'luu-tru', title: '4. Lưu trữ và bảo mật' },
  { id: 'quyen-cua-tre', title: '5. Quyền của trẻ' },
  { id: 'thu-hoi', title: '6. Thu hồi và gỡ app' },
  { id: 'lich-su', title: '7. Lịch sử đồng thuận' },
]

type Confirm = { kind: 'revoke' | 'unlink'; device: Device } | null

/** Màn Cài đặt và đồng thuận: toàn bộ điều khoản gom về một chỗ, kèm hai nút thu hồi đồng thuận / gỡ thiết bị của phụ huynh. */
export default function Policy() {
  const { state, dispatch } = useStore()
  const [active, setActive] = useState(SECTIONS[0]!.id)
  const [confirm, setConfirm] = useState<Confirm>(null)

  const child = state.children.find((c) => c.id === state.selectedChildId) ?? state.children[0]
  const devices = state.devices.filter((d) => d.childId === child?.id)
  const manageable = devices.filter((d) => isDeviceActive(d) || d.status === 'pending')

  // Mục lục tô đậm mục đang đọc: quan sát mục nào đang nằm gần đầu khung nhìn.
  useEffect(() => {
    const observer = new IntersectionObserver(
      (entries) => {
        const visible = entries.filter((e) => e.isIntersecting).sort((a, b) => a.boundingClientRect.top - b.boundingClientRect.top)[0]
        if (visible) setActive(visible.target.id)
      },
      { rootMargin: '0px 0px -65% 0px' },
    )
    for (const s of SECTIONS) {
      const el = document.getElementById(s.id)
      if (el) observer.observe(el)
    }
    return () => observer.disconnect()
  }, [])

  const goTo = (id: string) => {
    document.getElementById(id)?.scrollIntoView({ behavior: 'smooth', block: 'start' })
    setActive(id)
  }

  return (
    <>
      <Topbar title="Chính sách và quyền riêng tư" />
      <p className="-mt-2 text-xs text-faint">
        Cài đặt và đồng thuận / Chính sách · Bản {POLICY_VERSION} · cập nhật {POLICY_UPDATED}
      </p>

      <div className="flex items-start gap-4">
        <Card title="Mục lục" className="sticky top-4 hidden w-[220px] shrink-0 lg:block">
          <nav aria-label="Mục lục chính sách" className="flex flex-col gap-0.5">
            {SECTIONS.map((s) => (
              <button
                key={s.id}
                type="button"
                onClick={() => goTo(s.id)}
                aria-current={active === s.id ? 'true' : undefined}
                className={cn(
                  'rounded-[9px] px-3 py-2.5 text-left text-sm transition-colors duration-150',
                  active === s.id ? 'bg-primary font-semibold text-white' : 'text-muted hover:bg-primary-soft hover:text-ink',
                )}
              >
                {s.title}
              </button>
            ))}
          </nav>
        </Card>

        <div className="flex min-w-0 flex-1 flex-col gap-4">
          <Section id="thu-thap" title="Dữ liệu thu thập">
            <div role="table" aria-label="Dữ liệu thu thập" className="relative max-lg:overflow-x-auto">
              <div role="row" className="grid min-w-[480px] grid-cols-[minmax(0,1fr)_minmax(0,1.2fr)_150px] gap-3 pb-2 text-xs font-semibold text-faint">
                <span role="columnheader">Dữ liệu</span>
                <span role="columnheader">Dùng để làm gì</span>
                <span role="columnheader">Ai xem được</span>
              </div>
              {COLLECTED.map((item) => (
                <div key={item.name} role="row" className="grid min-w-[480px] grid-cols-[minmax(0,1fr)_minmax(0,1.2fr)_150px] items-center gap-3 border-t border-line py-2.5 text-sm">
                  <span role="cell" className="font-medium">{item.name}</span>
                  <span role="cell" className="text-muted">{item.purpose}</span>
                  <span role="cell">
                    <span className="inline-flex h-[26px] items-center rounded-full bg-blue-soft px-2.5 text-xs font-semibold text-blue-ink">Phụ huynh và trẻ</span>
                  </span>
                </div>
              ))}
            </div>
            <p className="mt-2 text-xs text-faint">{COLLECTED_NOTE}</p>
          </Section>

          <Section id="khong-thu-thap" title="Dữ liệu không thu thập">
            <ul className="flex flex-wrap gap-x-8 gap-y-1">
              {NOT_COLLECTED.map((item) => (
                <li key={item.name} className="flex items-center gap-2.5 py-1.5 text-sm">
                  <span className="grid size-6 shrink-0 place-items-center rounded-full bg-danger-soft text-danger">
                    <X className="size-3.5" strokeWidth={2.6} aria-hidden />
                  </span>
                  {item.name}
                </li>
              ))}
            </ul>
          </Section>

          <Section id="ai-xem" title="Ai xem được">
            <Bullets items={WHO_SEES} />
          </Section>

          <Section id="luu-tru" title="Lưu trữ và bảo mật">
            <Bullets items={STORAGE_LINES} />
          </Section>

          <Section id="quyen-cua-tre" title="Quyền của trẻ">
            <Bullets items={CHILD_RIGHTS_FOR_PARENT} />
          </Section>

          <Section id="thu-hoi" title="Thu hồi và gỡ app">
            <Bullets items={STOP_FOR_PARENT} />
            <div className="mt-4 border-t border-line pt-4">
              <b className="text-sm">Thiết bị của {child?.name ?? 'trẻ'}</b>
              {manageable.length === 0 ? (
                <p className="mt-2 text-sm text-muted">Không có thiết bị nào đang hoạt động để thu hồi hoặc gỡ.</p>
              ) : (
                <ul className="mt-2 flex flex-col gap-2">
                  {manageable.map((d) => (
                    <li key={d.id} className="flex flex-wrap items-center gap-x-4 gap-y-2 rounded-xl border border-line px-4 py-3">
                      <span className="min-w-0 flex-[1_1_180px] text-sm font-semibold">
                        {d.name}
                        <span className="ml-2 text-xs font-normal text-faint">{d.os}</span>
                      </span>
                      <div className="flex flex-wrap gap-2">
                        <Button size="sm" disabled={!isDeviceActive(d)} onClick={() => setConfirm({ kind: 'revoke', device: d })}>
                          Thu hồi đồng thuận
                        </Button>
                        <Button size="sm" onClick={() => setConfirm({ kind: 'unlink', device: d })}>
                          Gỡ thiết bị
                        </Button>
                      </div>
                    </li>
                  ))}
                </ul>
              )}
            </div>
          </Section>

          <Section id="lich-su" title="Lịch sử đồng thuận">
            {devices.every((d) => !d.consent.parentAt && !d.consent.childAt) ? (
              <p className="text-sm text-muted">Chưa có lần đồng thuận nào.</p>
            ) : (
              <ul className="flex flex-col">
                {devices.flatMap((d) => [
                  d.consent.parentAt && { at: d.consent.parentAt, text: `Phụ huynh đồng ý · ${d.name} · bản ${POLICY_VERSION}` },
                  d.consent.childAt && { at: d.consent.childAt, text: `${child?.name ?? 'Trẻ'} đồng ý · ${d.name} · bản ${POLICY_VERSION}` },
                ])
                  .filter((x): x is { at: string; text: string } => Boolean(x))
                  .sort((a, b) => a.at.localeCompare(b.at))
                  .map((x) => (
                    <li key={x.at + x.text} className="flex flex-wrap items-center gap-x-3 gap-y-1 border-t border-line py-2.5 text-sm first:border-t-0">
                      <span className="grid size-6 shrink-0 place-items-center rounded-full bg-accent text-white">
                        <Check className="size-3.5" strokeWidth={3} aria-hidden />
                      </span>
                      <span className="w-[130px] shrink-0 text-[13px] text-muted tabular-nums">
                        {formatDate(x.at)} {formatClock(x.at)}
                      </span>
                      {x.text}
                    </li>
                  ))}
              </ul>
            )}
          </Section>
        </div>
      </div>

      <Dialog
        open={confirm !== null}
        onClose={() => setConfirm(null)}
        title={confirm?.kind === 'revoke' ? 'Thu hồi đồng thuận?' : 'Gỡ thiết bị này?'}
        footer={
          <>
            <Button onClick={() => setConfirm(null)}>Hủy</Button>
            <Button
              variant="danger"
              onClick={() => {
                if (confirm) dispatch({ type: confirm.kind === 'revoke' ? 'revokeDevice' : 'unlinkDevice', deviceId: confirm.device.id })
                setConfirm(null)
              }}
            >
              {confirm?.kind === 'revoke' ? 'Thu hồi đồng thuận' : 'Gỡ thiết bị'}
            </Button>
          </>
        }
      >
        {confirm?.kind === 'revoke'
          ? `App trên “${confirm.device.name}” sẽ ngừng ghi dữ liệu ngay. Dữ liệu đã ghi vẫn còn cho tới khi bạn xóa hoặc quá hạn. ${child?.name ?? 'Trẻ'} sẽ thấy việc này trong Màn hình minh bạch.`
          : `“${confirm?.device.name}” sẽ bị gỡ khỏi danh sách và ngừng ghi dữ liệu. ${child?.name ?? 'Trẻ'} sẽ thấy việc này trong Màn hình minh bạch.`}
      </Dialog>
    </>
  )
}

function Section({ id, title, children }: { id: string; title: string; children: ReactNode }) {
  return (
    <section id={id} className="scroll-mt-4">
      <Card title={title}>{children}</Card>
    </section>
  )
}

function Bullets({ items }: { items: string[] }) {
  return (
    <ul className="flex flex-col">
      {items.map((t) => (
        <li key={t} className="flex items-start gap-1 py-1 text-sm text-muted">
          <Dot className="mt-0.5 size-5 shrink-0 text-primary" strokeWidth={5} aria-hidden />
          {t}
        </li>
      ))}
    </ul>
  )
}
