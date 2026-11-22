import { Check, Clock, Copy, ExternalLink, RefreshCw, TriangleAlert } from 'lucide-react'
import { useEffect, useRef, useState } from 'react'
import type { ReactNode } from 'react'
import { Button } from '../../components/ui/Button.tsx'
import { Card } from '../../components/ui/Card.tsx'
import { LinkButton } from '../../components/ui/LinkButton.tsx'
import { useStore } from '../../data/useStore.ts'
import { cn } from '../../lib/cn.ts'
import { diffMinutes, formatClock } from '../../lib/time.ts'

const CODE_LIFETIME_MIN = 10

const HOW_TO = [
  { title: 'Cài app trên máy Windows của trẻ', text: 'Dùng Windows 10 hoặc 11. Cần quyền quản trị để cài.', tile: 'bg-blue-soft text-blue-ink' },
  { title: 'Mở app và nhập mã bên cạnh', text: `Mã chỉ dùng một lần và hết hạn sau ${CODE_LIFETIME_MIN} phút.`, tile: 'bg-accent-soft text-accent' },
  { title: 'Trẻ đọc và đồng ý trên máy của mình', text: 'Chỉ khi trẻ đồng ý, thiết bị mới được ghép nối.', tile: 'bg-pink-soft text-pink-ink' },
]

type Props = {
  /** Máy đang chờ ghép nối. */
  deviceId: string
  onCancel: () => void
}

/**
 * Bước 3: hiện mã ghép nối và theo dõi trẻ làm gì trên máy của mình.
 * Mọi dòng trạng thái đọc từ state.pairing, nên khi trẻ nhập mã hay bấm đồng ý ở tab khác thì màn này tự đổi.
 */
export function PairingStep({ deviceId, onCancel }: Props) {
  const { state, dispatch } = useStore()
  const [copied, setCopied] = useState(false)
  const timer = useRef<number | undefined>(undefined)
  useEffect(() => () => window.clearTimeout(timer.current), [])

  const pairing = state.pairing?.deviceId === deviceId ? state.pairing : undefined

  if (!pairing) {
    return (
      <Card className="flex max-w-[560px] flex-col items-start gap-3">
        <h2 className="text-lg font-bold">Chưa có mã ghép nối cho máy này</h2>
        <p className="text-sm text-muted">Mã cũ đã được thay hoặc đã hủy. Tạo mã mới để trẻ nhập trên máy của mình.</p>
        <div className="flex gap-2">
          <Button variant="primary" icon={RefreshCw} onClick={() => dispatch({ type: 'regeneratePairingCode', deviceId })}>
            Tạo mã
          </Button>
          <Button onClick={onCancel}>Quay lại</Button>
        </div>
      </Card>
    )
  }

  const left = diffMinutes(state.now, pairing.expiresAt)
  const expired = left <= 0
  const fraction = Math.min(Math.max(left / CODE_LIFETIME_MIN, 0), 1)
  const circumference = 2 * Math.PI * 16
  const code = `${pairing.code.slice(0, 4)} ${pairing.code.slice(4)}`
  const declined = pairing.state === 'child-declined'
  const codeEntered = pairing.state === 'code-entered'

  const copy = async () => {
    try {
      await navigator.clipboard.writeText(pairing.code)
      setCopied(true)
      window.clearTimeout(timer.current)
      timer.current = window.setTimeout(() => setCopied(false), 2000)
    } catch {
      // Trình duyệt chặn clipboard: không sao, mã đang hiện to ngay trên màn để đọc.
    }
  }

  return (
    <>
      <div className="flex flex-wrap items-stretch gap-4">
        <Card title="Cách ghép nối" className="flex-[1.5_1_440px]">
          <ol className="mt-2 flex flex-col">
            {HOW_TO.map((item, i) => (
              <li key={item.title} className="flex gap-4">
                <div className="flex flex-col items-center">
                  <span className={cn('grid size-[38px] shrink-0 place-items-center rounded-full font-bold', item.tile)}>{i + 1}</span>
                  {i < HOW_TO.length - 1 && <i className="my-1.5 flex-1 border-l-2 border-dotted border-axis" aria-hidden />}
                </div>
                <div className={cn('pt-1.5', i < HOW_TO.length - 1 && 'pb-8')}>
                  <b className="text-base">{item.title}</b>
                  <p className="mt-0.5 text-[13px] text-muted">{item.text}</p>
                </div>
              </li>
            ))}
          </ol>
        </Card>

        <Card title="Mã ghép nối" className="flex flex-[1_1_340px] flex-col gap-3.5">
          <div
            role="img"
            aria-label={`Mã ghép nối ${code}`}
            className={cn(
              'rounded-card border px-3 py-[22px] text-center text-[clamp(30px,10vw,54px)] leading-[1.1] whitespace-nowrap font-bold tracking-[0.06em] tabular-nums transition-colors duration-200',
              expired ? 'border-line bg-gray-soft text-faint line-through' : 'border-blue-light/60 bg-primary-soft',
            )}
          >
            {code}
          </div>
          <div className="flex items-center justify-center gap-2.5 text-[13px] text-muted">
            <svg width="40" height="40" viewBox="0 0 40 40" role="img" aria-label={`Còn ${Math.round(fraction * 100)}% thời gian của mã`}>
              <g transform="rotate(-90 20 20)" fill="none" strokeWidth="5">
                <circle cx="20" cy="20" r="16" className="stroke-line" />
                <circle
                  cx="20"
                  cy="20"
                  r="16"
                  className={cn('animate-arc', expired ? 'stroke-danger-solid' : 'stroke-aqua')}
                  strokeLinecap="round"
                  strokeDasharray={`${fraction * circumference} ${circumference * 2}`}
                />
              </g>
            </svg>
            {expired ? (
              <span className="font-semibold text-danger">Mã đã hết hạn lúc {formatClock(pairing.expiresAt)}</span>
            ) : (
              <span>
                Mã có hiệu lực tới {formatClock(pairing.expiresAt)} (còn {left} phút)
              </span>
            )}
          </div>
          <div className="flex gap-2.5">
            <Button className="flex-1" icon={copied ? Check : Copy} disabled={expired} onClick={copy}>
              {copied ? 'Đã chép' : 'Sao chép mã'}
            </Button>
            <Button
              className="flex-1"
              variant={expired || declined ? 'primary' : 'secondary'}
              icon={RefreshCw}
              onClick={() => dispatch({ type: 'regeneratePairingCode', deviceId })}
            >
              Tạo mã mới
            </Button>
          </div>

          <div className="flex flex-col gap-0.5 border-t border-line pt-3.5" role="status" aria-live="polite">
            <b className="mb-1 text-sm">Trạng thái</b>
            <StatusLine done>Phụ huynh đã đồng ý</StatusLine>
            <StatusLine done={codeEntered || declined} waiting={!codeEntered && !declined}>
              {codeEntered || declined ? 'Máy của trẻ đã nhập mã' : 'Máy của trẻ nhập mã (đang chờ...)'}
            </StatusLine>
            <StatusLine failed={declined} waiting={codeEntered}>
              {declined ? 'Trẻ chưa đồng ý' : codeEntered ? 'Trẻ đang đọc và quyết định (đang chờ...)' : 'Trẻ đã đồng ý'}
            </StatusLine>
          </div>
          {declined && (
            <p className="flex items-start gap-2 rounded-control bg-danger-soft px-3 py-2.5 text-[13px] text-danger">
              <TriangleAlert className="mt-0.5 size-4 shrink-0" aria-hidden />
              Trẻ chưa đồng ý ghép nối nên app chưa được kích hoạt. Bạn có thể trao đổi với trẻ rồi tạo mã mới.
            </p>
          )}
        </Card>
      </div>

      <div className="flex flex-wrap items-center gap-3">
        <Button onClick={onCancel}>Hủy ghép nối</Button>
        <LinkButton to="/may-tre/ghep-noi" target="_blank" rel="noreferrer" variant="ghost" icon={ExternalLink}>
          Mở máy của trẻ để thử (tab mới)
        </LinkButton>
      </div>
    </>
  )
}

function StatusLine({ done, waiting, failed, children }: { done?: boolean; waiting?: boolean; failed?: boolean; children: ReactNode }) {
  return (
    <div className={cn('flex items-center gap-2.5 py-1.5 text-sm', !done && !waiting && !failed && 'text-faint')}>
      {done ? (
        <span className="grid size-6 shrink-0 place-items-center rounded-full bg-accent text-white">
          <Check className="size-3.5" strokeWidth={3} aria-hidden />
        </span>
      ) : waiting ? (
        <span className="grid size-6 shrink-0 place-items-center rounded-full border-2 border-dashed border-yellow text-yellow-ink">
          <Clock className="size-3" strokeWidth={2.6} aria-hidden />
        </span>
      ) : failed ? (
        <span className="grid size-6 shrink-0 place-items-center rounded-full bg-danger-soft text-danger">
          <TriangleAlert className="size-3.5" aria-hidden />
        </span>
      ) : (
        <span className="size-6 shrink-0 rounded-full border-2 border-axis" aria-hidden />
      )}
      {children}
    </div>
  )
}
