import { CircleAlert } from 'lucide-react'
import { useId } from 'react'
import type { ComponentProps, ReactNode } from 'react'
import { cn } from '../../lib/cn.ts'

export type TextFieldProps = ComponentProps<'input'> & {
  label: string
  /** Có lỗi thì ô viền đỏ, câu báo lỗi hiện ngay dưới ô (kèm icon, không chỉ dựa vào màu). */
  error?: string
  hint?: string
  /** Phần nằm đè lên đầu bên phải của ô, ví dụ nút "Hiện" của ô mật khẩu. */
  adornment?: ReactNode
}

export function TextField({ label, error, hint, adornment, id, className, ...rest }: TextFieldProps) {
  const autoId = useId()
  const inputId = id ?? autoId
  const errorId = `${inputId}-error`
  const hintId = `${inputId}-hint`
  const describedBy = [error && errorId, hint && hintId].filter(Boolean).join(' ') || undefined

  return (
    <div className="flex flex-col gap-1.5">
      <label htmlFor={inputId} className="text-[13px] font-semibold">
        {label}
      </label>
      <div className="relative">
        <input
          id={inputId}
          aria-invalid={error ? true : undefined}
          aria-describedby={describedBy}
          className={cn(
            'h-[46px] w-full rounded-control bg-surface px-3.5 text-sm text-ink transition-[border-color] duration-150 placeholder:text-faint',
            'disabled:cursor-not-allowed disabled:bg-gray-soft disabled:text-faint',
            error ? 'border-2 border-danger-solid' : 'border border-axis focus:border-primary',
            Boolean(adornment) && 'pr-16',
            className,
          )}
          {...rest}
        />
        {adornment && <div className="absolute inset-y-0 right-2 flex items-center">{adornment}</div>}
      </div>
      {error && (
        <p id={errorId} className="flex items-center gap-1.5 text-xs font-semibold text-danger">
          <CircleAlert className="size-3.5 shrink-0" aria-hidden />
          {error}
        </p>
      )}
      {hint && (
        <p id={hintId} className="text-xs text-faint">
          {hint}
        </p>
      )}
    </div>
  )
}
