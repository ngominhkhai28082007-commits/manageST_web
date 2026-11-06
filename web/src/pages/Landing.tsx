import { CalendarDays, Check, ChevronDown, Clock, Eye, Inbox, LayoutGrid, LineChart, Link2, LogOut, MonitorSmartphone, ShieldCheck, X } from 'lucide-react'
import type { LucideIcon } from 'lucide-react'
import type { ReactNode } from 'react'
import { Link } from 'react-router-dom'
import { QuotaRing } from '../components/charts/QuotaRing.tsx'
import { StackedBars } from '../components/charts/StackedBars.tsx'
import { LinkButton } from '../components/ui/LinkButton.tsx'
import { COLLECTED, NOT_COLLECTED, RETENTION_DAYS } from '../content/policy.ts'

// ---- Dữ liệu minh họa (chỉ để vẽ trang giới thiệu, không phải dữ liệu thật) ------------------------------------

const RING_TODAY = { 'Trò chơi': 50, 'Học tập': 25, 'Giải trí': 20, Khác: 40 }
const RING_QUOTA = 240

const WEEK = [
  { label: 'T6', quota: 240, byGroup: { 'Trò chơi': 50, 'Học tập': 32, 'Giải trí': 26, Khác: 22 } },
  { label: 'T7', quota: 300, byGroup: { 'Trò chơi': 62, 'Học tập': 44, 'Giải trí': 34, Khác: 30 } },
  { label: 'CN', quota: 300, byGroup: { 'Trò chơi': 56, 'Học tập': 38, 'Giải trí': 30, Khác: 26 } },
  { label: 'T2', quota: 240, byGroup: { 'Trò chơi': 34, 'Học tập': 24, 'Giải trí': 18, Khác: 14 } },
  { label: 'T3', quota: 240, byGroup: { 'Trò chơi': 42, 'Học tập': 28, 'Giải trí': 22, Khác: 18 } },
  { label: 'T4', quota: 240, byGroup: { 'Trò chơi': 52, 'Học tập': 41, 'Giải trí': 33, Khác: 19 } },
  { label: 'Hôm nay', quota: 240, byGroup: { 'Trò chơi': 50, 'Học tập': 25, 'Giải trí': 20, Khác: 40 } },
]

const NAV = [
  ['tinh-nang', 'Tính năng'],
  ['cach-hoat-dong', 'Cách hoạt động'],
  ['minh-bach', 'Minh bạch'],
  ['hoi-dap', 'Câu hỏi thường gặp'],
] as const

const FEATURES: Array<{ icon: LucideIcon; tone: string; title: string; text: string }> = [
  {
    icon: CalendarDays,
    tone: 'bg-accent-soft text-accent',
    title: 'Quota và lịch tuần',
    text: 'Đặt số giờ cho từng ngày, thêm khung giờ ngủ hoặc giờ học. Sắp hết quota hoặc tới giờ khóa, máy nhắc con trước.',
  },
  {
    icon: LayoutGrid,
    tone: 'bg-orange-soft text-orange-ink',
    title: 'Ứng dụng và tên miền',
    text: 'Cho phép, giới hạn hoặc chặn từng ứng dụng. Chặn tên miền theo danh sách; app chỉ ghi tên miền, không ghi nội dung trang web.',
  },
  {
    icon: Inbox,
    tone: 'bg-yellow-soft text-yellow-ink',
    title: 'Duyệt yêu cầu xin thêm giờ',
    text: 'Con xin thêm giờ kèm lý do. Bố mẹ duyệt hoặc từ chối ngay trên dashboard, máy của con cập nhật liền.',
  },
  {
    icon: LineChart,
    tone: 'bg-blue-soft text-blue-ink',
    title: 'Báo cáo 7 và 30 ngày',
    text: 'Ống xếp chồng theo nhóm ứng dụng, cả ống là quota của ngày, vòng tròn tỉ lệ. Nhìn một lần là hiểu.',
  },
]

const STEPS = [
  { tone: 'bg-blue-soft text-blue-ink', title: 'Tạo tài khoản và thêm thiết bị', text: 'Nhập thông tin của con, rồi đọc kỹ những dữ liệu app thu thập và không thu thập.' },
  { tone: 'bg-accent-soft text-accent', title: 'Ghép nối bằng mã', text: 'Bố mẹ đồng ý trước và tạo mã. Con nhập mã trên máy của mình, tự đọc và tự bấm đồng ý.' },
  { tone: 'bg-pink-soft text-pink-ink', title: 'Đặt quota, theo dõi', text: 'Đặt quota và lịch tuần, rồi xem Tổng quan và Báo cáo bất cứ lúc nào. Con cũng xem được đúng những gì bố mẹ xem.' },
]

const RIGHTS: Array<{ icon: LucideIcon; tone: string; title: string; text: string }> = [
  { icon: Clock, tone: 'bg-accent-soft text-accent', title: 'Luôn thấy app đang chạy', text: 'Biểu tượng đồng hồ luôn hiện ở khay hệ thống. Con không ẩn được, app không giấu được.' },
  { icon: Eye, tone: 'bg-blue-soft text-blue-ink', title: 'Xem lại đúng dữ liệu bố mẹ xem', text: 'Màn hình minh bạch trên máy của con đọc cùng một nguồn dữ liệu với dashboard của bố mẹ.' },
  { icon: LogOut, tone: 'bg-pink-soft text-pink-ink', title: 'Thu hồi hoặc gỡ app bất cứ lúc nào', text: 'Con gửi yêu cầu thu hồi đồng thuận (bố mẹ chỉ xác nhận), hoặc tự gỡ app. App ngừng ghi ngay.' },
]

const FAQ = [
  { q: 'App có chạy ẩn trên máy của con không?', a: 'Không. Biểu tượng đồng hồ luôn hiện ở khay hệ thống, con không ẩn được và app không giấu được.' },
  { q: 'Bố mẹ có đọc được tin nhắn hay thấy màn hình của con không?', a: 'Không. App không thu thập tin nhắn, phím gõ, ảnh chụp màn hình, camera hay micro. Với trang web, app chỉ ghi tên miền, không ghi nội dung.' },
  { q: 'Dữ liệu được lưu bao lâu, ở đâu?', a: `Lưu trên máy chủ của gia đình (mạng LAN hoặc VPS) và truyền qua HTTPS. Dữ liệu giữ ${RETENTION_DAYS} ngày rồi tự xóa. Phụ huynh có thể xóa toàn bộ dữ liệu của con bất cứ lúc nào. Không bán, không chia sẻ cho bên thứ ba.` },
  { q: 'Máy nào dùng được?', a: 'Hiện hỗ trợ máy tính Windows 10 và 11.' },
  { q: 'Nếu con muốn dừng thì sao?', a: 'Con gửi yêu cầu thu hồi đồng thuận, bố mẹ chỉ xác nhận chứ không từ chối được. Con cũng có thể tự gỡ app bất cứ lúc nào.' },
]

// ---- Các mảnh nhỏ dùng lại ----------------------------------------------------------------------------------------

/** Cuộn mượt tới một mục, trừ khi người dùng đã chọn giảm chuyển động. */
function jumpTo(id: string) {
  const reduce = window.matchMedia('(prefers-reduced-motion: reduce)').matches
  document.getElementById(id)?.scrollIntoView({ behavior: reduce ? 'auto' : 'smooth', block: 'start' })
}

function Eyebrow({ tone, children }: { tone: string; children: ReactNode }) {
  return <span className={`inline-flex h-8 w-fit items-center gap-1.5 rounded-full px-3.5 text-[13px] font-semibold ${tone}`}>{children}</span>
}

function Section({ id, className = '', children }: { id?: string; className?: string; children: ReactNode }) {
  return (
    <section id={id} className={`scroll-mt-4 py-20 ${className}`}>
      <div className="mx-auto w-full max-w-[1160px] px-8">{children}</div>
    </section>
  )
}

function Brand({ small = false }: { small?: boolean }) {
  return (
    <span className={`flex items-center gap-2.5 font-bold ${small ? 'text-[15px]' : 'text-base'}`}>
      <span className={`grid place-items-center bg-primary text-white ${small ? 'size-[30px] rounded-[9px]' : 'size-9 rounded-control'}`}>
        <Clock className={small ? 'size-4' : 'size-5'} aria-hidden />
      </span>
      Giờ Xanh
    </span>
  )
}

const FEATURE_CARD = 'flex flex-col gap-3 rounded-card border border-line bg-surface p-6'

function Feature({ icon: Icon, tone, title, text, flat }: { icon: LucideIcon; tone: string; title: string; text: string; flat?: boolean }) {
  return (
    <article className={`${FEATURE_CARD} ${flat ? 'bg-canvas' : ''}`}>
      <span className={`grid size-12 place-items-center rounded-2xl ${tone}`}>
        <Icon className="size-6" aria-hidden />
      </span>
      <h3 className="text-lg font-bold">{title}</h3>
      <p className="text-[15px] leading-relaxed text-muted">{text}</p>
    </article>
  )
}

function Bullet({ ok, children }: { ok: boolean; children: ReactNode }) {
  return (
    <li className="flex items-center gap-2.5 py-1.5 text-[15px]">
      <span className={`grid size-6 shrink-0 place-items-center rounded-full ${ok ? 'bg-accent text-white' : 'bg-danger-soft text-danger'}`}>
        {ok ? <Check className="size-3.5" strokeWidth={3} aria-hidden /> : <X className="size-3.5" strokeWidth={2.6} aria-hidden />}
      </span>
      {children}
    </li>
  )
}

// ---- Trang -------------------------------------------------------------------------------------------------------------

/**
 * Trang giới thiệu: nói rõ app làm gì và, quan trọng hơn, nói rõ những gì app KHÔNG làm (Quy định 4).
 * Danh sách "thu thập / không thu thập" lấy từ content/policy.ts, cùng nguồn với màn đồng thuận và màn Chính sách,
 * nên trang giới thiệu không thể hứa khác với những gì app làm thật.
 */
export default function Landing() {
  return (
    <div className="overflow-hidden bg-canvas">
      <header className="mx-auto flex w-full max-w-[1160px] items-center justify-between gap-6 px-8 py-6">
        <Brand />
        <nav aria-label="Điều hướng trang" className="flex gap-7 text-sm font-semibold text-muted">
          {NAV.map(([id, label]) => (
            <a
              key={id}
              href={`#${id}`}
              onClick={(e) => {
                e.preventDefault()
                jumpTo(id)
              }}
              className="rounded-md transition-colors duration-150 hover:text-ink"
            >
              {label}
            </a>
          ))}
        </nav>
        <div className="flex gap-2.5">
          <LinkButton to="/dang-nhap">Đăng nhập</LinkButton>
          <LinkButton to="/dang-ky" variant="primary">
            Tạo tài khoản
          </LinkButton>
        </div>
      </header>

      {/* Mở đầu */}
      <section className="mx-auto flex w-full max-w-[1160px] flex-wrap items-center gap-x-12 gap-y-14 px-8 pt-10 pb-24">
        <div className="flex min-w-0 flex-[1_1_460px] flex-col items-start gap-5">
          <Eyebrow tone="bg-accent-soft text-accent">
            <MonitorSmartphone className="size-4" aria-hidden />
            Dành cho máy tính Windows
          </Eyebrow>
          <h1 className="text-[44px] leading-[1.15] font-bold tracking-tight">
            Cùng con xây dựng <span className="shadow-[inset_0_-0.3em_0_var(--color-yellow-bright)]">thói quen</span> dùng máy tính
          </h1>
          <p className="max-w-[540px] text-lg leading-relaxed text-muted">
            Bố mẹ đặt giờ dùng và theo dõi bằng biểu đồ dễ đọc. Con luôn thấy app đang chạy, và xem lại đúng những gì bố mẹ xem.
          </p>
          <div className="mt-1.5 flex flex-wrap gap-3">
            <LinkButton to="/dang-ky" variant="primary" className="h-12 px-6">
              Tạo tài khoản phụ huynh
            </LinkButton>
            <button
              type="button"
              onClick={() => jumpTo('cach-hoat-dong')}
              className="inline-flex h-12 items-center rounded-control border border-axis bg-surface px-6 text-sm font-semibold transition-[transform,background-color] duration-150 ease-out-strong hover:bg-primary-soft active:scale-[0.97]"
            >
              Xem cách hoạt động
            </button>
          </div>
          <p className="flex items-center gap-2 text-sm text-muted">
            <ShieldCheck className="size-5 shrink-0 text-accent" aria-hidden />
            Cần cả bố mẹ và con cùng đồng ý trước khi app hoạt động.
          </p>
        </div>

        <div
          role="img"
          aria-label="Minh họa: dashboard của phụ huynh và đồng hồ trên máy của trẻ cùng đọc một nguồn dữ liệu"
          className="relative h-[560px] min-w-0 max-w-[560px] flex-[1_1_440px]"
        >
          <i aria-hidden className="absolute top-[30px] -right-10 size-[410px] rounded-full bg-blue-soft" />
          <i aria-hidden className="absolute bottom-0 -left-2.5 size-[130px] rounded-full bg-yellow-soft" />
          <i aria-hidden className="absolute top-[-6px] right-[70px] size-[90px] rounded-full bg-pink-soft" />
          <i aria-hidden className="absolute top-[-10px] left-[170px] size-16 rounded-full bg-accent-soft" />

          <div className="absolute top-0 left-0 w-[336px] rounded-card border border-line bg-surface px-5 py-[18px] shadow-float">
            <div className="mb-3 flex items-center justify-between">
              <b className="text-[15px]">Quota hôm nay</b>
              <span className="rounded-full bg-blue-soft px-2.5 py-1 text-xs font-semibold text-blue-ink">Phụ huynh xem</span>
            </div>
            <QuotaRing byGroup={RING_TODAY} quota={RING_QUOTA} legend={false} />
          </div>

          <div className="absolute right-0 bottom-0 w-[284px] overflow-hidden rounded-[18px] border border-axis bg-surface shadow-float">
            <div className="flex items-center justify-between gap-2 border-b border-line px-4 py-3">
              <span className="flex items-center gap-2 text-[13px] font-bold">
                <span className="grid size-6 place-items-center rounded-[7px] bg-primary text-white">
                  <Clock className="size-3.5" aria-hidden />
                </span>
                Giờ Xanh
              </span>
              <span className="inline-flex h-[22px] items-center gap-1.5 rounded-full bg-accent-soft px-2.5 text-[11px] font-semibold text-accent">
                <i className="size-1.5 rounded-full bg-current" aria-hidden />
                Đang hoạt động
              </span>
            </div>
            <div className="flex flex-col gap-2.5 px-4 pt-3.5 pb-4">
              <div>
                <span className="text-xs text-muted">Con xem: còn lại hôm nay</span>
                <div className="text-[30px] leading-[1.15] font-bold tracking-tight">1 giờ 45 phút</div>
              </div>
              <div className="flex h-2.5 gap-0.5 overflow-hidden rounded-[5px] bg-gray-soft" aria-hidden>
                <i className="w-[20.83%] bg-cat-game" />
                <i className="w-[10.42%] bg-cat-study" />
                <i className="w-[8.33%] bg-cat-fun" />
                <i className="w-[16.67%] bg-cat-other" />
              </div>
              <div className="flex justify-between text-[11px] text-muted">
                <span>Đã dùng 2 giờ 15 phút</span>
                <span>Quota 4 giờ</span>
              </div>
              <span className="grid h-10 place-items-center rounded-control bg-primary text-[13px] font-semibold text-white">Xin thêm giờ</span>
            </div>
          </div>

          <span className="absolute bottom-[62px] left-[34px] inline-flex h-8 items-center gap-1.5 rounded-full border border-accent/25 bg-accent-soft px-3.5 text-[13px] font-semibold text-accent">
            <Link2 className="size-[15px]" aria-hidden />
            Cùng một nguồn dữ liệu
          </span>
        </div>
      </section>

      {/* Tính năng */}
      <Section id="tinh-nang" className="pt-6">
        <div className="flex flex-col gap-10">
          <div className="flex max-w-[680px] flex-col items-start gap-3.5">
            <Eyebrow tone="bg-blue-soft text-blue-ink">Tính năng</Eyebrow>
            <h2 className="text-[34px] leading-tight font-bold tracking-tight">Đủ để quản lý giờ dùng máy, không hơn</h2>
            <p className="text-lg leading-relaxed text-muted">Bốn việc bố mẹ cần làm hằng ngày, gọn trong một dashboard.</p>
          </div>
          <div className="grid grid-cols-4 gap-[18px]">
            {FEATURES.map((f) => (
              <Feature key={f.title} {...f} />
            ))}
          </div>
        </div>
      </Section>

      {/* Cách hoạt động */}
      <Section id="cach-hoat-dong" className="bg-surface">
        <div className="flex flex-col gap-11">
          <div className="flex max-w-[680px] flex-col items-start gap-3.5">
            <Eyebrow tone="bg-accent-soft text-accent">Cách hoạt động</Eyebrow>
            <h2 className="text-[34px] leading-tight font-bold tracking-tight">Ba bước, cả hai bên cùng đồng ý</h2>
          </div>
          <ol className="grid grid-cols-3 gap-8">
            {STEPS.map((step, i) => (
              <li key={step.title} className="flex flex-col gap-3.5">
                <span className={`grid size-11 place-items-center rounded-full text-lg font-bold ${step.tone}`}>{i + 1}</span>
                <h3 className="text-xl font-bold">{step.title}</h3>
                <p className="text-[15px] leading-[1.7] text-muted">{step.text}</p>
              </li>
            ))}
          </ol>
        </div>
      </Section>

      {/* Báo cáo */}
      <Section id="bieu-do">
        <div className="flex flex-wrap items-center gap-10">
          <div className="flex min-w-0 flex-[1_1_320px] flex-col items-start gap-4">
            <Eyebrow tone="bg-orange-soft text-orange-ink">Báo cáo</Eyebrow>
            <h2 className="text-[34px] leading-tight font-bold tracking-tight">Nhìn một lần là hiểu con dùng máy thế nào</h2>
            <p className="text-base leading-relaxed text-muted">Mỗi nhóm ứng dụng một màu cố định ở mọi biểu đồ, nên bố mẹ và con đọc cùng một cách.</p>
            <ul className="mt-1.5 flex flex-col gap-3 text-[15px] text-muted">
              {['Ống xếp chồng theo bốn nhóm ứng dụng', 'Cả ống là quota của ngày, nên thấy ngay ngày nào sát giới hạn', 'Vòng tròn cho biết hôm nay còn bao nhiêu quota'].map((text) => (
                <li key={text} className="flex items-start gap-2.5">
                  <span className="mt-px grid size-[22px] shrink-0 place-items-center rounded-full bg-accent text-white">
                    <Check className="size-3.5" strokeWidth={3} aria-hidden />
                  </span>
                  {text}
                </li>
              ))}
            </ul>
          </div>
          <div className="min-w-0 flex-[1.5_1_520px] rounded-card border border-line bg-surface p-6 shadow-float">
            <h3 className="mb-2 text-base font-bold">Thời gian dùng theo ngày</h3>
            <StackedBars days={WEEK} />
          </div>
        </div>
      </Section>

      {/* Minh bạch */}
      <Section id="minh-bach" className="bg-surface">
        <div className="flex flex-col gap-10">
          <div className="flex max-w-[760px] flex-col items-start gap-3.5">
            <Eyebrow tone="bg-pink-soft text-pink-ink">Minh bạch</Eyebrow>
            <h2 className="text-[34px] leading-tight font-bold tracking-tight">Con biết, con thấy, con có quyền</h2>
            <p className="text-lg leading-relaxed text-muted">App dựa trên sự đồng thuận của cả hai bên: không chạy ẩn, không giấu biểu tượng, không chống gỡ cài đặt.</p>
          </div>
          <div className="grid grid-cols-2 gap-[18px]">
            <div className="rounded-card border border-line bg-canvas p-6">
              <h3 className="mb-2 text-lg font-bold">Bố mẹ thấy gì</h3>
              <ul>
                {COLLECTED.map((item) => (
                  <Bullet key={item.name} ok>
                    {item.name}
                  </Bullet>
                ))}
              </ul>
            </div>
            <div className="rounded-card border border-line bg-canvas p-6">
              <h3 className="mb-2 text-lg font-bold">Bố mẹ không thấy gì</h3>
              <ul>
                {NOT_COLLECTED.map((item) => (
                  <Bullet key={item.name} ok={false}>
                    {item.name}
                  </Bullet>
                ))}
              </ul>
            </div>
          </div>
          <div className="grid grid-cols-3 gap-[18px]">
            {RIGHTS.map((r) => (
              <Feature key={r.title} {...r} flat />
            ))}
          </div>
          <Link to="/chinh-sach" className="w-fit rounded-md text-[15px] font-semibold text-primary underline underline-offset-4">
            Đọc toàn bộ Chính sách và quyền riêng tư
          </Link>
        </div>
      </Section>

      {/* Hỏi đáp */}
      <Section id="hoi-dap">
        <div className="flex flex-wrap items-start gap-x-14 gap-y-10">
          <div className="flex flex-[1_1_280px] flex-col items-start gap-3.5">
            <Eyebrow tone="bg-yellow-soft text-yellow-ink">Câu hỏi thường gặp</Eyebrow>
            <h2 className="text-[34px] leading-tight font-bold tracking-tight">Những điều bố mẹ và con hay hỏi</h2>
          </div>
          <div className="min-w-0 flex-[2_1_520px] divide-y divide-line rounded-card border border-line bg-surface">
            {FAQ.map((item, i) => (
              <details key={item.q} open={i === 0} className="group px-6 py-4">
                <summary className="flex cursor-pointer list-none items-center justify-between gap-4 rounded-md text-base font-semibold [&::-webkit-details-marker]:hidden">
                  {item.q}
                  <ChevronDown className="size-5 shrink-0 text-faint transition-transform duration-200 ease-out-strong group-open:rotate-180" aria-hidden />
                </summary>
                <p className="mt-2.5 text-[15px] leading-relaxed text-muted">{item.a}</p>
              </details>
            ))}
          </div>
        </div>
      </Section>

      {/* Kêu gọi */}
      <section className="mx-auto w-full max-w-[1160px] px-8 pb-20">
        <div className="relative flex flex-wrap items-center justify-between gap-7 overflow-hidden rounded-[28px] bg-primary px-12 py-14 text-white">
          <i aria-hidden className="absolute -top-[120px] -right-[70px] size-[300px] rounded-full bg-primary-hover" />
          <i aria-hidden className="absolute -bottom-20 -left-[50px] size-40 rounded-full bg-primary-hover" />
          <div className="relative max-w-[560px]">
            <h2 className="text-[34px] leading-tight font-bold tracking-tight">Sẵn sàng thêm máy đầu tiên?</h2>
            <p className="mt-2.5 text-[17px] leading-relaxed text-primary-soft">Ba bước: thông tin của con, đồng thuận, ghép nối.</p>
          </div>
          <div className="relative flex flex-wrap gap-3">
            <Link
              to="/dang-ky"
              className="inline-flex h-12 items-center rounded-control bg-surface px-6 text-sm font-semibold text-primary-hover transition-transform duration-150 ease-out-strong active:scale-[0.97]"
            >
              Tạo tài khoản phụ huynh
            </Link>
            <Link
              to="/dang-nhap"
              className="inline-flex h-12 items-center rounded-control border border-blue-light px-6 text-sm font-semibold text-white transition-transform duration-150 ease-out-strong active:scale-[0.97]"
            >
              Đăng nhập
            </Link>
          </div>
        </div>
      </section>

      <footer className="mx-auto flex w-full max-w-[1160px] flex-wrap items-center justify-between gap-x-6 gap-y-4 border-t border-line px-8 pt-5 pb-10 text-sm">
        <Brand small />
        <nav aria-label="Liên kết chân trang" className="flex flex-wrap gap-x-6 gap-y-1.5 font-semibold text-muted">
          <Link to="/chinh-sach" className="rounded-md hover:text-ink">
            Chính sách
          </Link>
          <Link to="/dang-nhap" className="rounded-md hover:text-ink">
            Đăng nhập
          </Link>
          <Link to="/dang-ky" className="rounded-md hover:text-ink">
            Tạo tài khoản
          </Link>
          <Link to="/vao" className="rounded-md hover:text-ink">
            Dùng thử hai bên
          </Link>
        </nav>
        <span className="text-[13px] text-faint">© 2026 Giờ Xanh</span>
      </footer>
    </div>
  )
}
