import { useState } from 'react'
import { OtpInput } from '../components/ui/OtpInput.tsx'

/**
 * Ô nhập mã của bước xác thực hai bước: mã 6 số trong ứng dụng, hoặc (khi mất điện thoại) một mã dự phòng 10 ký tự.
 * Giá trị trả về là chuỗi người dùng gõ; máy chủ tự phân biệt hai loại bằng độ dài.
 */
export function SecondFactorInput({ value, onChange, invalid, autoFocus }: { value: string; onChange: (v: string) => void; invalid?: boolean; autoFocus?: boolean }) {
  const [backup, setBackup] = useState(false)
  return (
    <div className="flex flex-col items-center gap-3">
      {backup ? (
        <OtpInput key="backup" label="Mã dự phòng 10 ký tự" length={10} charset="code" value={value} onChange={onChange} invalid={invalid} autoFocus />
      ) : (
        <OtpInput key="app" label="Mã xác thực 6 số" value={value} onChange={onChange} invalid={invalid} autoFocus={autoFocus} />
      )}
      <button
        type="button"
        onClick={() => {
          setBackup((b) => !b)
          onChange('')
        }}
        className="rounded-md text-[13px] font-semibold text-primary underline underline-offset-4"
      >
        {backup ? 'Dùng mã 6 số trong ứng dụng' : 'Mất điện thoại? Dùng mã dự phòng'}
      </button>
    </div>
  )
}
