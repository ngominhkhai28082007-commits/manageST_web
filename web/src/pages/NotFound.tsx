import { Compass } from 'lucide-react'
import { Link } from 'react-router-dom'

// Đường dẫn gõ sai hoặc màn chưa làm: báo rõ và có đường quay về, không để màn trắng.
export default function NotFound() {
  return (
    <main className="mx-auto flex min-h-screen max-w-md flex-col items-center justify-center gap-4 px-6 text-center">
      <span className="grid size-16 place-items-center rounded-full bg-yellow-soft text-yellow-ink">
        <Compass className="size-8" aria-hidden />
      </span>
      <h1 className="text-2xl font-bold">Chưa có trang này</h1>
      <p className="text-muted">Đường dẫn có thể bị gõ sai, hoặc màn này sẽ được làm ở bước sau.</p>
      <Link
        to="/"
        className="mt-2 inline-flex h-11 items-center rounded-control bg-primary px-5 font-semibold text-white transition-[background-color,transform] duration-150 hover:bg-primary-hover active:scale-[0.97]"
      >
        Về trang đầu
      </Link>
    </main>
  )
}
