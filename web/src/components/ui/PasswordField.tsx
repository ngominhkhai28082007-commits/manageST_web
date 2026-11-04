import { useState } from 'react'
import { TextField } from './TextField.tsx'
import type { TextFieldProps } from './TextField.tsx'

/** Ô mật khẩu có nút "Hiện" / "Ẩn" để người dùng tự kiểm tra mình gõ gì. */
export function PasswordField(props: Omit<TextFieldProps, 'type' | 'adornment'>) {
  const [shown, setShown] = useState(false)
  return (
    <TextField
      {...props}
      type={shown ? 'text' : 'password'}
      adornment={
        <button
          type="button"
          onClick={() => setShown((v) => !v)}
          aria-pressed={shown}
          className="rounded-md px-2 py-1 text-[13px] font-semibold text-primary underline underline-offset-4"
        >
          {shown ? 'Ẩn' : 'Hiện'}
        </button>
      }
    />
  )
}
