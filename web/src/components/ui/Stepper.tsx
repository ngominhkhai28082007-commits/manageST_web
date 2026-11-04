import { Check } from 'lucide-react'
import { cn } from '../../lib/cn.ts'

type Props = {
  steps: string[]
  /** Bước đang làm, đếm từ 0. Các bước trước nó đã xong, các bước sau chưa tới. */
  current: number
}

export function Stepper({ steps, current }: Props) {
  return (
    <ol className="grid grid-cols-[repeat(auto-fit,minmax(min(200px,100%),1fr))] gap-3">
      {steps.map((step, i) => {
        const state = i < current ? 'done' : i === current ? 'current' : 'todo'
        return (
          <li
            key={step}
            aria-current={state === 'current' ? 'step' : undefined}
            className={cn(
              'flex h-[46px] items-center gap-2.5 rounded-full border px-4 transition-colors duration-200',
              state === 'done' && 'border-aqua/40 bg-accent-soft font-semibold text-accent',
              state === 'current' && 'border-primary bg-primary font-semibold text-white',
              state === 'todo' && 'border-dashed border-axis text-faint',
            )}
          >
            <span
              className={cn(
                'grid size-[26px] shrink-0 place-items-center rounded-full text-[13px] font-bold',
                state === 'done' && 'bg-accent text-white',
                state === 'current' && 'bg-white text-primary',
                state === 'todo' && 'bg-gray-soft',
              )}
            >
              {state === 'done' ? <Check className="size-3.5" strokeWidth={3} aria-hidden /> : i + 1}
            </span>
            <span className="truncate">{step}</span>
            {state === 'done' && <span className="sr-only">(đã xong)</span>}
          </li>
        )
      })}
    </ol>
  )
}
