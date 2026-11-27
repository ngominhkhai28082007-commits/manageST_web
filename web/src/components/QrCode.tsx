import { useMemo } from 'react'
import { qrPath } from '../lib/qr.ts'

/**
 * Mã QR vẽ bằng SVG (không ảnh ngoài, nên không cần nới chính sách nội dung của trang). Luôn chữ đen nền trắng kể cả khi giao diện tối,
 * vì ứng dụng quét cần độ tương phản chuẩn và một vùng trắng quanh mã.
 */
export function QrCode({ value, label, size = 192 }: { value: string; label: string; size?: number }) {
  const { count, path } = useMemo(() => qrPath(value), [value])
  const margin = 4
  const box = count + margin * 2
  return (
    <svg
      role="img"
      aria-label={label}
      viewBox={`${-margin} ${-margin} ${box} ${box}`}
      width={size}
      height={size}
      shapeRendering="crispEdges"
      className="rounded-control bg-white"
    >
      <path d={path} fill="#000" />
    </svg>
  )
}
