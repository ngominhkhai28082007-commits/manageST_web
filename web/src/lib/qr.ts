import qrcode from 'qrcode-generator'

/** Mã QR thành một đường vẽ SVG: mỗi ô đen là một hình vuông 1×1. `count` là số ô mỗi cạnh. */
export function qrPath(value: string): { count: number; path: string } {
  const qr = qrcode(0, 'M')
  qr.addData(value)
  qr.make()
  const count = qr.getModuleCount()
  let path = ''
  for (let y = 0; y < count; y++) for (let x = 0; x < count; x++) if (qr.isDark(y, x)) path += `M${x} ${y}h1v1h-1z`
  return { count, path }
}
