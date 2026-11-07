import { ArrowLeft, Check, X } from 'lucide-react'
import type { ReactNode } from 'react'
import { Link } from 'react-router-dom'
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
} from '../content/policy.ts'

/** Chính sách đọc được khi chưa đăng nhập (link ở màn Đăng ký). Cùng nội dung với màn Cài đặt và đồng thuận. */
export default function PublicPolicy() {
  return (
    <main className="mx-auto flex max-w-[760px] flex-col gap-6 px-6 py-10">
      <Link to="/dang-ky" className="inline-flex w-fit items-center gap-2 rounded-md text-sm font-semibold text-primary">
        <ArrowLeft className="size-4" aria-hidden />
        Quay lại
      </Link>
      <div>
        <h1 className="text-3xl font-bold tracking-tight">Chính sách và quyền riêng tư</h1>
        <p className="mt-1 text-sm text-muted">
          Bản {POLICY_VERSION} · cập nhật {POLICY_UPDATED}
        </p>
      </div>

      <Block title="Dữ liệu thu thập">
        <ul className="flex flex-col gap-2">
          {COLLECTED.map((c) => (
            <li key={c.name} className="flex items-start gap-2.5 text-sm">
              <Check className="mt-0.5 size-4 shrink-0 text-accent" aria-hidden />
              <span>
                <b>{c.name}</b> · {c.purpose}
              </span>
            </li>
          ))}
        </ul>
        <p className="mt-2 text-xs text-faint">{COLLECTED_NOTE}</p>
      </Block>
      <Block title="Dữ liệu không thu thập">
        <ul className="flex flex-col gap-2">
          {NOT_COLLECTED.map((c) => (
            <li key={c.name} className="flex items-center gap-2.5 text-sm">
              <X className="size-4 shrink-0 text-danger" aria-hidden />
              {c.name}
            </li>
          ))}
        </ul>
      </Block>
      <Block title="Ai xem được">{WHO_SEES.map((t) => <p key={t} className="text-sm text-muted">{t}</p>)}</Block>
      <Block title="Lưu trữ và bảo mật">{STORAGE_LINES.map((t) => <p key={t} className="text-sm text-muted">{t}</p>)}</Block>
      <Block title="Quyền của trẻ">{CHILD_RIGHTS_FOR_PARENT.map((t) => <p key={t} className="text-sm text-muted">{t}</p>)}</Block>
      <Block title="Thu hồi và gỡ app">{STOP_FOR_PARENT.map((t) => <p key={t} className="text-sm text-muted">{t}</p>)}</Block>
    </main>
  )
}

function Block({ title, children }: { title: string; children: ReactNode }) {
  return (
    <section className="flex flex-col gap-2 rounded-card border border-line bg-surface p-5">
      <h2 className="text-base font-semibold">{title}</h2>
      {children}
    </section>
  )
}
