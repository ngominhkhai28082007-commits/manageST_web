import { CircleAlert, CircleCheck } from 'lucide-react'
import type { ReactNode } from 'react'
import { Button } from '../components/ui/Button.tsx'

export function OrDivider() {
  return (
    <div className="flex items-center gap-3 text-[13px] text-faint before:h-px before:flex-1 before:bg-line after:h-px after:flex-1 after:bg-line">
      hoặc
    </div>
  )
}

export function GoogleButton({ onClick, disabled }: { onClick: () => void; disabled?: boolean }) {
  return (
    <Button className="h-12 w-full" disabled={disabled} onClick={onClick}>
      <span className="grid size-6 place-items-center rounded-full bg-gray-soft text-[13px] font-bold text-muted" aria-hidden>
        G
      </span>
      Tiếp tục với Google
    </Button>
  )
}

/** Hộp thông báo lớn trên form (đăng nhập sai, đổi mật khẩu xong...). role="alert" cho lỗi, "status" cho thông báo thường. */
export function Notice({ tone, title, children }: { tone: 'error' | 'ok'; title: string; children?: ReactNode }) {
  const error = tone === 'error'
  return (
    <div
      role={error ? 'alert' : 'status'}
      className={`flex gap-2.5 rounded-xl border px-3.5 py-3 ${error ? 'border-danger-solid/30 bg-danger-soft text-danger' : 'border-aqua/40 bg-accent-soft text-accent'}`}
    >
      {error ? <CircleAlert className="mt-0.5 size-[18px] shrink-0" aria-hidden /> : <CircleCheck className="mt-0.5 size-[18px] shrink-0" aria-hidden />}
      <div>
        <b className="block text-sm">{title}</b>
        {children && <span className="text-[13px]">{children}</span>}
      </div>
    </div>
  )
}
