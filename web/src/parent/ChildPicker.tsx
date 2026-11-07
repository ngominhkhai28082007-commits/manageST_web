import { Check, ChevronDown, Plus } from 'lucide-react'
import { useEffect, useRef, useState } from 'react'
import { Link } from 'react-router-dom'
import { Avatar } from '../components/ui/Avatar.tsx'
import { useStore } from '../data/useStore.ts'
import { cn } from '../lib/cn.ts'

/** Chọn trẻ đang xem. Lựa chọn nằm trong dữ liệu chung (selectedChildId) nên mọi màn của phụ huynh cùng đổi theo. */
export function ChildPicker() {
  const { state, dispatch } = useStore()
  const [open, setOpen] = useState(false)
  const root = useRef<HTMLDivElement>(null)
  const trigger = useRef<HTMLButtonElement>(null)

  const current = state.children.find((c) => c.id === state.selectedChildId) ?? state.children[0]

  useEffect(() => {
    if (!open) return
    const onPointerDown = (e: PointerEvent) => {
      if (!root.current?.contains(e.target as Node)) setOpen(false)
    }
    const onKeyDown = (e: KeyboardEvent) => {
      if (e.key !== 'Escape') return
      setOpen(false)
      trigger.current?.focus()
    }
    document.addEventListener('pointerdown', onPointerDown)
    document.addEventListener('keydown', onKeyDown)
    return () => {
      document.removeEventListener('pointerdown', onPointerDown)
      document.removeEventListener('keydown', onKeyDown)
    }
  }, [open])

  if (!current) {
    return (
      <Link
        to="/phu-huynh/them-thiet-bi"
        className="inline-flex h-11 items-center gap-2 rounded-control border border-axis bg-surface px-4 text-sm font-semibold transition-[background-color,transform] duration-150 ease-out-strong hover:bg-primary-soft active:scale-[0.97]"
      >
        <Plus className="size-[18px]" aria-hidden />
        Thêm trẻ
      </Link>
    )
  }

  const choose = (childId: string) => {
    dispatch({ type: 'selectChild', childId })
    setOpen(false)
    trigger.current?.focus()
  }

  return (
    <div ref={root} className="relative">
      <button
        ref={trigger}
        type="button"
        aria-expanded={open}
        aria-controls="child-picker-list"
        onClick={() => setOpen((v) => !v)}
        className="inline-flex h-11 items-center gap-2.5 rounded-control border border-axis bg-surface pr-3 pl-2 text-sm font-semibold transition-[background-color,border-color,transform] duration-150 ease-out-strong hover:border-primary hover:bg-primary-soft active:scale-[0.97]"
      >
        <Avatar name={current.name} size="sm" />
        Chọn trẻ: {current.name}
        <ChevronDown
          className={cn('size-[18px] transition-transform duration-200 ease-out-strong', open && 'rotate-180')}
          aria-hidden
        />
      </button>

      {open && (
        <div
          id="child-picker-list"
          className="absolute top-full right-0 z-20 mt-2 w-64 origin-top-right animate-menu-in rounded-card border border-line bg-surface p-1.5 shadow-float"
        >
          <ul className="flex flex-col gap-0.5">
            {state.children.map((child) => {
              const selected = child.id === current.id
              return (
                <li key={child.id}>
                  <button
                    type="button"
                    autoFocus={selected}
                    aria-current={selected ? 'true' : undefined}
                    onClick={() => choose(child.id)}
                    className="flex h-12 w-full items-center gap-3 rounded-control px-2 text-left transition-colors duration-150 hover:bg-primary-soft"
                  >
                    <Avatar name={child.name} size="sm" />
                    <span className="flex-1">
                      <span className="block text-sm font-semibold">{child.name}</span>
                      <span className="block text-xs text-muted">Sinh năm {child.birthYear}</span>
                    </span>
                    {selected && <Check className="size-[18px] text-primary" aria-hidden />}
                  </button>
                </li>
              )
            })}
          </ul>
          <Link
            to="/phu-huynh/them-thiet-bi"
            onClick={() => setOpen(false)}
            className="mt-1 flex h-11 items-center gap-2 rounded-control border-t border-line px-2 text-sm font-semibold text-primary transition-colors duration-150 hover:bg-primary-soft"
          >
            <Plus className="size-[18px]" aria-hidden />
            Thêm thiết bị
          </Link>
        </div>
      )}
    </div>
  )
}
