type ClassPart = string | false | null | undefined

/** Ghép các class lại với nhau, bỏ qua giá trị rỗng. Ví dụ: cn("a", cond && "b") */
export function cn(...parts: ClassPart[]): string {
  return parts.filter(Boolean).join(' ')
}
