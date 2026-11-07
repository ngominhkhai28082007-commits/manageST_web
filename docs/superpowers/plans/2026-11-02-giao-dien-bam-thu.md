# Giao diện bấm thử — Kế hoạch triển khai

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Web React chạy trên localhost, bấm được toàn bộ các màn trong `wireframe/` cho cả phụ huynh và máy của trẻ, với dữ liệu mẫu dùng chung.

**Architecture:** Một kho dữ liệu thuần (reducer + selector, có kiểm thử) đóng vai "máy chủ giả", lưu vào `localStorage` và đồng bộ giữa các tab. Ba vùng giao diện (`/phu-huynh`, `/may-tre`, tài khoản) chỉ đọc qua selector và ghi qua action. Màn hình minh bạch và Tổng quan dùng chung một selector, để Quy định 4 được đảm bảo ngay trong code.

**Tech Stack:** Vite + React + TypeScript, Tailwind CSS v4 (`@tailwindcss/vite`), react-router-dom, lucide-react, vitest.

**Spec:** `docs/superpowers/specs/2026-11-02-giao-dien-bam-thu-design.md`

## Global Constraints

- **Quy định 3 (bắt buộc):** trước mỗi *Bước* (nhóm task) phải giải thích ngắn, hỏi tối đa 3 câu về cơ chế, chờ người dùng nói "ổn" rồi mới viết code. Xong bước thì tóm tắt đã đổi gì, ở file nào, chạy ra sao.
- **Git:** chỉ commit khi người dùng bảo. Định dạng `<loại>: <mô tả ngắn>`. Không push lên `main`. Chạy `git status` trước khi commit.
- Toàn bộ code nằm trong `web/`. Chữ trên giao diện bằng tiếng Việt. Với trẻ thì xưng "bạn", gọi phụ huynh là "bố mẹ".
- Chỉ làm màn máy tính, khung tối thiểu 1280px.
- Màu dùng đúng token trong spec mục 4.1 (`canvas #F4F9FC`, `surface #FFFFFF`, `line #DCEAF3`, `ink #0E2433`, `muted #4F6676`, `primary #0369A1`, `primary-soft #E0F2FE`, `accent #3F6212/#E7F7C9`, `warning #92400E/#FEF3C7`, `danger #B42318/#FEE4E2`). Không viết mã màu trực tiếp trong JSX.
- Font Be Vietnam Pro (400/500/600/700), số liệu dùng `tabular-nums`.
- Không dùng glassmorphism, gradient tím, hiệu ứng phát sáng. Chuyển động dài 150–250ms, ease-out, chỉ đổi `transform`/`opacity`. Tôn trọng `prefers-reduced-motion`.
- Icon chỉ dùng `lucide-react`, không dùng emoji. Nút chỉ có icon phải có `aria-label`.
- Giờ giả lập ban đầu: `2026-10-22T20:30:00` (Thứ Năm), giờ địa phương, không có `Z`.
- Tài khoản mẫu: SĐT `0912345678`, tên `an.me`, mật khẩu `matkhau123`. Google mẫu: `tenminhhoa@gmail.com` (chưa có tài khoản).
- Khóa lưu trữ: `localStorage["gio-xanh:v1"]`. Bước lệnh: 600ms.
- Không màn nào của phụ huynh hiện dữ liệu về trẻ mà Màn hình minh bạch không hiện.

## Review Focus

1. **Hai tab cùng ghi một lúc** (trẻ gửi yêu cầu đúng lúc phụ huynh duyệt yêu cầu khác) thì không được mất thay đổi nào. Kiểm thử ở Task 5: `dispatch nối tiếp từ hai kho trên cùng storage thì giữ cả hai thay đổi`.
2. **`localStorage` hỏng hoặc khác phiên bản** (do sửa `types.ts` ở bước sau) thì app phải quay về dữ liệu mẫu, không được ra màn trắng. Kiểm thử ở Task 5: `loadState trả seed khi JSON hỏng / sai version`.
3. **Thời gian còn lại bị âm** khi dùng quá quota (Công cụ demo) thì hiện 0 và "Đã hết giờ", không hiện "-15 phút". Kiểm thử ở Task 3: `remainingToday không âm`.
4. **Ô "Đổi số phút" bỏ trống, bằng 0, số âm hoặc chữ** thì không được duyệt mà phải báo lỗi. Kiểm thử ở Task 4: `validateGrantMinutes`.
5. **Thao tác trên máy đã gỡ app hoặc đã thu hồi** (gửi yêu cầu, Công cụ demo cộng giờ) thì không có tác dụng và nút bị vô hiệu hóa. Kiểm thử ở Task 4: `sendTimeRequest trên máy đã thu hồi không đổi state`.

---

## Bước 1 — Khung dự án và kho dữ liệu

### Task 1: Dựng dự án Vite + Tailwind + màn `/`

**Files:**
- Create: `web/` (mẫu `npm create vite@latest web -- --template react-ts`), `web/vite.config.ts`, `web/src/index.css`, `web/src/App.tsx`, `web/src/main.tsx`, `web/src/pages/Home.tsx`, `web/src/lib/cn.ts`
- Modify: `web/index.html` (lang `vi`, title "Giờ Xanh", preconnect + link Google Fonts Be Vietnam Pro), `.gitignore` (thêm `web/node_modules`, `web/dist`)

**Interfaces:**
- Produces: `cn(...parts: (string | false | null | undefined)[]): string`. Các class Tailwind theo token: `bg-canvas`, `bg-surface`, `border-line`, `text-ink`, `text-muted`, `bg-primary`, `bg-primary-soft`, `text-accent`, `bg-accent-soft`, `text-warning`, `bg-warning-soft`, `text-danger`, `bg-danger-soft`. Font mặc định `--font-sans: "Be Vietnam Pro", system-ui, sans-serif`. Bo góc `--radius-control: 8px`, `--radius-card: 12px`, `--radius-dialog: 16px`.

- [ ] **Step 1:** Tạo dự án, cài `tailwindcss @tailwindcss/vite react-router-dom lucide-react` và `-D vitest`. Thêm script `"test": "vitest run"`.
- [ ] **Step 2:** `vite.config.ts` gồm plugin `react()` và `tailwindcss()`, cùng `test: { environment: "node" }`. Trong `index.css`: `@import "tailwindcss";`, `@theme { ...token... }`, nền body `canvas`, chữ `ink`, và khối `@media (prefers-reduced-motion: reduce)` tắt animation/transition.
- [ ] **Step 3:** `App.tsx` dùng `BrowserRouter` với route `/` → `Home`. `Home` có logo "Giờ Xanh", 2 thẻ lớn "Dashboard phụ huynh" (→ `/phu-huynh`; từ Task 18 trở đi, chưa đăng nhập thì layout tự chuyển sang `/dang-nhap`) và "Máy của trẻ" (→ `/may-tre`), gợi ý "Mở hai tab cạnh nhau để thấy hai bên đồng bộ".
- [ ] **Step 4:** Chạy `npm run build` (phải xong, không lỗi TypeScript) và `npm run dev`, mở `http://localhost:5173/`. Kết quả mong đợi: hai thẻ hiện đúng font và màu.
- [ ] **Step 5:** Commit (hỏi người dùng trước): `feat: scaffold web prototype with tailwind theme`

### Task 2: Thư viện thời gian `lib/time.ts`

**Files:** Create `web/src/lib/time.ts`, Test `web/src/lib/time.test.ts`

**Interfaces:**
- Produces:
  - `type DayKey = "T2" | "T3" | "T4" | "T5" | "T6" | "T7" | "CN"`
  - `dayKeyOf(iso: string): DayKey`
  - `formatDuration(min: number): string`
  - `formatShortHours(min: number): string`
  - `formatWhen(iso: string, nowIso: string): string`
  - `formatClock(iso: string): string` (`"20:30"`)
  - `formatDate(iso: string): string` (`"22/10"`)
  - `addMinutes(iso: string, min: number): string`
  - `minutesOfDay(hhmm: string): number`

- [ ] **Step 1: Viết test**
```ts
expect(formatDuration(135)).toBe("2 giờ 15 phút");
expect(formatDuration(60)).toBe("1 giờ");
expect(formatDuration(45)).toBe("45 phút");
expect(formatDuration(0)).toBe("0 phút");
expect(formatShortHours(210)).toBe("3g30");
expect(formatShortHours(240)).toBe("4g00");
const now = "2026-10-22T20:30:00";
expect(dayKeyOf(now)).toBe("T5");
expect(formatWhen("2026-10-22T20:25:00", now)).toBe("5 phút trước");
expect(formatWhen("2026-10-22T18:05:00", now)).toBe("Hôm nay 18:05");
expect(formatWhen("2026-10-21T21:10:00", now)).toBe("Hôm qua 21:10");
expect(formatWhen("2026-10-20T19:40:00", now)).toBe("T3 19:40");
expect(formatWhen("2026-10-01T20:15:00", now)).toBe("01/10 20:15");
expect(minutesOfDay("21:00")).toBe(1260);
```
- [ ] **Step 2:** `npm test`. Mong đợi: FAIL (chưa có hàm).
- [ ] **Step 3:** Viết các hàm. Chuỗi ISO không có `Z` được hiểu là giờ địa phương. Quy tắc `formatWhen`: dưới 60 phút → "N phút trước"; cùng ngày → "Hôm nay HH:MM"; hôm trước → "Hôm qua HH:MM"; trong 6 ngày → "<DayKey> HH:MM"; còn lại → "DD/MM HH:MM".
- [ ] **Step 4:** `npm test`. Mong đợi: PASS.
- [ ] **Step 5:** Commit (hỏi trước): `feat: add vietnamese time formatting helpers`

### Task 3: Kiểu dữ liệu, dữ liệu mẫu và selector

**Files:** Create `web/src/data/types.ts`, `web/src/data/seed.ts`, `web/src/data/selectors.ts`, Test `web/src/data/selectors.test.ts`

**Interfaces:**
- Consumes: `DayKey`, `dayKeyOf`, `minutesOfDay` (Task 2)
- Produces (`types.ts`):
  - `Child { id; name; birthYear }`
  - `Device { id; childId; name; os: "Windows 10" | "Windows 11"; status: "online" | "offline" | "uninstalled" | "revoked" | "pending"; lastSeen: string; consent: { parentAt?: string; childAt?: string } }`
  - `Schedule { id; name; kind: "lock" | "block-games"; from: string; to: string; days: DayKey[] }`
  - `AppEntry { id; name; group: AppGroup; rule: "allow" | "limit" | "block"; limitMinutes?: number; blockedBy?: string /* schedule id */; isNew?: boolean }`
  - `AppGroup = "Trò chơi" | "Công cụ" | "Học tập" | "Giải trí" | "Liên lạc" | "Sáng tạo" | "Chưa phân loại"`
  - `Policy { quotaMode: "same" | "per-day"; dailyQuota: Record<DayKey, number>; bonusToday: number; reminderMinutes: number; schedules: Schedule[]; apps: AppEntry[]; domainMode: "blocklist" | "allowlist"; domains: string[]; notifyNewApps: boolean }`
  - `UsageDay { date: string /* YYYY-MM-DD */; byApp: Record<string, number>; byDomain: Record<string, number> }`
  - `ChildRequest { id; childId; deviceId; kind: "time" | "app" | "site" | "revoke"; createdAt; minutes?; appId?; domain?; reason?; note?; status: "pending" | "approved" | "rejected" | "cancelled" | "confirmed"; decidedAt?; grantedMinutes?; parentMessage?; commandId? }`
  - `Command { id; deviceId; kind: "grant-time" | "open-app" | "open-site" | "delete-data" | "policy" | "revoke"; state: "sent" | "received" | "applied" | "failed" | "cancelled"; createdAt; appliedAt?; requestId? }`
  - `AuditEntry { id; at; actor: "parent" | "child" | "system"; childId?; action: string; detail: string }`
  - `Pairing { code; expiresAt; childId; deviceId; state: "waiting" | "code-entered" | "child-agreed" | "child-declined"; error?: string }`
  - `Account { phone; username; password?; googleEmail?; displayName }`
  - `AppState { version: 1; now; accounts: Account[]; sessionUser?: string; selectedChildId; children: Child[]; devices: Device[]; policies: Record<string, Policy>; usage: Record<string, UsageDay[]>; requests: ChildRequest[]; commands: Command[]; audit: AuditEntry[]; pairing?: Pairing; deletions: { childId; startedAt; serverDoneAt; commandId }[] }`
- Produces (`seed.ts`): `createSeed(): AppState`. Số liệu lấy đúng theo wireframe. Bé An (`child-an`, 2015) có `device-an-pc` (Win 11, online, đồng ý 01/10 20:12/20:15) và `device-an-laptop` (Win 10, uninstalled 20/10 18:30). Bé Minh (`child-minh`, 2018) có `device-minh-pc` (pending, phụ huynh đã đồng ý). Quota T2–T6 là 240, T7 và CN là 300. Lịch tuần gồm 3 khung trong `quan-ly/01`. 9 ứng dụng và 6 tên miền bị chặn theo `quan-ly/02`. Hôm nay dùng tổng 135 phút (Trò chơi A 50, Trình duyệt 40, Học trực tuyến 25, Trình phát video 20). 7 ngày từ T6 đến hôm nay là 210/270/240/150/180/225/135 phút. Có 30 ngày dữ liệu để Báo cáo 30 ngày có số. Yêu cầu và nhật ký theo `quan-ly/04`, `06`, `08`.
- Produces (`selectors.ts`): `quotaToday(s, childId): number` (quota ngày + `bonusToday`) · `usedToday(s, childId): number` · `remainingToday(s, childId): number` (≥ 0) · `usageByDay(s, childId, days: 7 | 30): { date; label: string; minutes: number; byGroup: Record<AppGroup, number>; quota: number }[]` · `topApps(s, childId, range: "today" | "7d", limit: number): { appId; name; minutes; share: number }[]` · `topDomains(s, childId, range, limit): { domain; minutes }[]` · `pendingRequests(s, childId?: string): ChildRequest[]` · `auditForChild(s, childId): AuditEntry[]` · `parentViewsOfChild(s, childId): AuditEntry[]` · `nextLock(s, childId): { name; at: string } | null` · `activeAppBlock(s, childId, appId): { reason: string; until: string } | null` · `isDeviceActive(d: Device): boolean` (online hoặc offline) · **`getChildDashboard(s, childId)`**: trả `{ used, quota, remaining, topApps, topDomains, last7, requests, parentViews }`. Tổng quan và Màn hình minh bạch đều gọi hàm này.

- [ ] **Step 1: Viết test**
```ts
const s = createSeed();
expect(usedToday(s, "child-an")).toBe(135);
expect(quotaToday(s, "child-an")).toBe(240);
expect(remainingToday(s, "child-an")).toBe(105);
expect(pendingRequests(s, "child-an").filter(r => r.kind === "time")).toHaveLength(2);
expect(topApps(s, "child-an", "today", 4).map(a => a.minutes)).toEqual([50, 40, 25, 20]);
expect(usageByDay(s, "child-an", 7).map(d => d.minutes)).toEqual([210, 270, 240, 150, 180, 225, 135]);
expect(nextLock(s, "child-an")).toEqual({ name: "Giờ ngủ ngày thường", at: "21:00" });
expect(activeAppBlock(s, "child-an", "app-game-a")?.until).toBe("21:00");
// remainingToday không âm
const over = structuredClone(s); over.usage["child-an"].at(-1)!.byApp["app-browser"] += 200;
expect(remainingToday(over, "child-an")).toBe(0);
```
- [ ] **Step 2:** `npm test`. Mong đợi: FAIL.
- [ ] **Step 3:** Viết `types.ts`, `seed.ts`, `selectors.ts`. `seed.ts` tính mọi mốc thời gian lùi từ `now` bằng `addMinutes`.
- [ ] **Step 4:** `npm test`. Mong đợi: PASS.
- [ ] **Step 5:** Commit (hỏi trước): `feat: add data model, seed data and selectors`

### Task 4: Reducer (các hành động)

**Files:** Create `web/src/data/actions.ts`, `web/src/data/reducer.ts`, `web/src/data/validation.ts`, Test `web/src/data/reducer.test.ts`

**Interfaces:**
- Consumes: Task 2, Task 3
- Produces: `type Action` (discriminated union theo `type`). Các action:
  - **Chung:** `reset`, `selectChild {childId}`
  - **Yêu cầu:** `sendTimeRequest {deviceId, minutes, reason, note?}`, `sendAppRequest {deviceId, appId, minutes, reason}`, `sendSiteRequest {deviceId, domain}`, `cancelRequest {requestId}`, `approveRequest {requestId, minutes, message?}`, `rejectRequest {requestId, message?}`, `sendRevokeRequest {deviceId, note?}`, `confirmRevoke {requestId}`
  - **Máy trẻ:** `uninstallApp {deviceId}`
  - **Chính sách:** `addBonusTime {childId, minutes}`, `savePolicy {childId, policy}`
  - **Lệnh:** `advanceCommands {}`, `cancelCommand {commandId}`, `retryCommand {commandId}`
  - **Thiết bị và dữ liệu:** `setDeviceOnline {deviceId, online}`, `deleteChildData {childId}`, `removeDevice {deviceId}`, `logView {childId, what: "Báo cáo" | "Nhật ký truy cập"}`
  - **Ghép nối:** `startPairing {childId?, childName, birthYear, deviceName, os}`, `regeneratePairingCode {}`, `enterPairingCode {code}`, `childConsent {agree}`, `cancelPairing {}`
  - **Công cụ demo:** `demoAddUsage {deviceId, minutes}`, `demoUseAllQuota {deviceId}`, `demoSetNow {iso}`
  - **Tài khoản:** `register {phone, username, password}`, `login {username}`, `googleSignIn {email, create}`, `resetPassword {username, password}`, `logout {}`
- Produces: `reducer(s: AppState, a: Action): AppState` (hàm thuần, có kèm `idFactory` cho test) · `validateGrantMinutes(v: string): string | null` · `isScheduleOverlap(a: Schedule, b: Schedule): boolean`

- [ ] **Step 1: Viết test**
```ts
// duyệt yêu cầu thì cộng giờ và tạo lệnh
let s = reducer(createSeed(), { type: "approveRequest", requestId: "req-1", minutes: 15, message: "Nhớ nghỉ mắt nhé." });
expect(s.requests.find(r => r.id === "req-1")).toMatchObject({ status: "approved", grantedMinutes: 15 });
expect(s.commands.at(-1)).toMatchObject({ kind: "grant-time", state: "sent" });
expect(s.audit.at(-1)).toMatchObject({ actor: "parent", action: "Duyệt yêu cầu" });
// remainingToday chỉ tăng khi lệnh "applied"
expect(remainingToday(s, "child-an")).toBe(105);
s = reducer(reducer(s, { type: "advanceCommands" }), { type: "advanceCommands" });
expect(remainingToday(s, "child-an")).toBe(120);
// máy offline thì lệnh đứng ở "sent"
let off = reducer(createSeed(), { type: "setDeviceOnline", deviceId: "device-an-pc", online: false });
off = reducer(off, { type: "addBonusTime", childId: "child-an", minutes: 30 });
off = reducer(off, { type: "advanceCommands" });
expect(off.commands.at(-1)!.state).toBe("sent");
// đang có yêu cầu chờ thì trẻ không gửi thêm được
const seed = createSeed();
expect(reducer(seed, { type: "sendTimeRequest", deviceId: "device-an-pc", minutes: 15, reason: "Khác" })).toBe(seed);
// máy đã thu hồi thì không làm gì
const rev = { ...seed, devices: seed.devices.map(d => d.id === "device-an-pc" ? { ...d, status: "revoked" as const } : d) };
expect(reducer(rev, { type: "demoAddUsage", deviceId: "device-an-pc", minutes: 15 })).toBe(rev);
// thu hồi thì không có đường từ chối, xác nhận là ngừng ghi
let r = reducer(seed, { type: "confirmRevoke", requestId: "req-revoke" });
expect(r.devices.find(d => d.id === "device-an-pc")!.status).toBe("revoked");
// xóa dữ liệu: xóa usage và requests, giữ policy và audit, ghi audit
r = reducer(seed, { type: "deleteChildData", childId: "child-an" });
expect(usedToday(r, "child-an")).toBe(0);
expect(r.requests.filter(q => q.childId === "child-an")).toHaveLength(0);
expect(r.policies["child-an"]).toEqual(seed.policies["child-an"]);
expect(r.audit.at(-1)).toMatchObject({ action: "Xóa toàn bộ dữ liệu" });
// kiểm tra giá trị
expect(validateGrantMinutes("")).toBe("Nhập số phút.");
expect(validateGrantMinutes("0")).toBe("Số phút phải từ 1 đến 240.");
expect(validateGrantMinutes("abc")).toBe("Nhập số phút.");
expect(validateGrantMinutes("30")).toBeNull();
expect(isScheduleOverlap(sched("19:00","21:00",["T2"]), sched("20:00","22:00",["T2"]))).toBe(true);
expect(isScheduleOverlap(sched("21:00","07:00",["T2"]), sched("06:00","08:00",["T2"]))).toBe(true); // qua nửa đêm
```
- [ ] **Step 2:** `npm test`. Mong đợi: FAIL.
- [ ] **Step 3:** Viết `reducer`. Action không hợp lệ thì trả về **đúng object cũ** (để `toBe` đúng). `advanceCommands` đẩy mỗi lệnh chưa xong lên một bậc (`sent` → `received` → `applied`) nếu máy online. Khi lệnh `grant-time` chuyển sang `applied` thì cộng `bonusToday`. Khi lệnh `delete-data` chuyển sang `applied` thì ghi audit "Máy trẻ đã xóa dữ liệu". Mọi action của phụ huynh hoặc trẻ đều ghi một `AuditEntry` (chữ giống `quan-ly/06`).
- [ ] **Step 4:** `npm test`. Mong đợi: PASS.
- [ ] **Step 5:** Commit (hỏi trước): `feat: add store reducer with simulated device commands`

### Task 5: Store React, lưu trữ và đồng bộ giữa các tab

**Files:** Create `web/src/data/persistence.ts`, `web/src/data/store.tsx`, Test `web/src/data/persistence.test.ts`. Modify `web/src/main.tsx` (bọc `<StoreProvider>`).

**Interfaces:**
- Consumes: `reducer`, `createSeed`, `Action`, `AppState`
- Produces:
  - `loadState(storage: Pick<Storage, "getItem">): AppState`: JSON hỏng hoặc `version !== 1` thì trả `createSeed()`.
  - `commit(storage: Pick<Storage, "getItem" | "setItem">, action: Action): AppState`: đọc bản mới nhất trong storage, áp action, ghi lại.
  - `StoreProvider` · `useStore(): { state: AppState; dispatch: (a: Action) => void }`
  - `useSelector<T>(fn: (s: AppState) => T): T`

- [ ] **Step 1: Viết test**
```ts
const mem = fakeStorage();
expect(loadState(fakeStorage({ "gio-xanh:v1": "{oops" })).version).toBe(1);
expect(loadState(fakeStorage({ "gio-xanh:v1": JSON.stringify({ version: 0 }) }))).toEqual(createSeed());
// hai kho cùng ghi: giữ cả hai thay đổi
commit(mem, { type: "rejectRequest", requestId: "req-2" });           // tab phụ huynh
commit(mem, { type: "cancelRequest", requestId: "req-1" });           // tab trẻ (state cũ trong bộ nhớ)
const final = loadState(mem);
expect(final.requests.find(r => r.id === "req-2")!.status).toBe("rejected");
expect(final.requests.find(r => r.id === "req-1")!.status).toBe("cancelled");
```
- [ ] **Step 2:** `npm test`. Mong đợi: FAIL.
- [ ] **Step 3:** Viết `persistence.ts`, sau đó viết `store.tsx`: `dispatch` gọi `commit(localStorage, a)` rồi `setState`. Lắng nghe `window` sự kiện `storage` với khóa `gio-xanh:v1` thì `setState(loadState(localStorage))`. Mỗi tab chạy `setInterval` 600ms gọi `advanceCommands`, nhưng chỉ khi còn lệnh chưa xong.
- [ ] **Step 4:** `npm test` (PASS) và `npm run build` (không lỗi).
- [ ] **Step 5:** Commit (hỏi trước): `feat: persist store and sync between tabs`

### Task 6: Bộ thành phần giao diện dùng chung

**Files:** Create trong `web/src/components/ui/`: `Button.tsx`, `Card.tsx`, `Badge.tsx`, `Dialog.tsx`, `TextField.tsx`, `PasswordField.tsx`, `Segmented.tsx`, `Stepper.tsx`, `ProgressBar.tsx`, `Avatar.tsx`, `EmptyState.tsx`, `CommandProgress.tsx`. Create trong `web/src/components/charts/`: `WeekBars.tsx`, `QuotaRing.tsx`, `StackedBars.tsx`, `ShareBar.tsx`.

**Interfaces:**
- Produces:
  - `Button { variant: "primary" | "secondary" | "ghost" | "danger"; size?: "sm" | "md"; loading?: boolean; icon?: LucideIcon } & ButtonHTMLAttributes`
  - `Card { title?: ReactNode; action?: ReactNode; children }`
  - `Badge { tone: "neutral" | "primary" | "accent" | "warning" | "danger"; children }`
  - `Dialog { open; onClose; title; children; footer }`: `role="dialog"`, khóa focus bên trong, Esc để đóng, focus trả về nút đã mở
  - `TextField { label; error?; hint? } & InputHTMLAttributes`: có `<label htmlFor>`, lỗi đặt dưới ô kèm icon và `aria-describedby`
  - `PasswordField`: như TextField, thêm nút "Hiện" / "Ẩn"
  - `Segmented<T> { options: { value: T; label }[]; value; onChange }`
  - `Stepper { steps: string[]; current: number }`
  - `ProgressBar { value: number; max: number; tone? }`
  - `Avatar { name; size? }`
  - `EmptyState { icon; title; children; action? }`
  - `CommandProgress { command: Command; onCancel?; onRetry?; deviceLastSeen?: string }`: 3 nấc "Đã gửi · Máy trẻ đã nhận · Đã áp dụng" hoặc "Thất bại"
  - `WeekBars { days: { label; minutes; quota }[]; highlightLast?: boolean }`
  - `QuotaRing { used; quota }`
  - `StackedBars { days: { label; byGroup; quota }[] }`
  - `ShareBar { value: number /* 0..1 */ }`
- Chuyển động: `Dialog` mở bằng fade cộng `scale(0.96 → 1)` trong 200ms ease-out. `Button` khi `:active` có `scale(0.97)`. Riêng `ProgressBar` thì animate thanh bằng `transform: scaleX`, không đổi `width`.

- [ ] **Step 1:** Trước khi viết, gọi skill `emil-design-eng` để lấy nguyên tắc chuyển động và độ hoàn thiện cho các thành phần trên.
- [ ] **Step 2:** Viết các thành phần, chỉ dùng class token.
- [ ] **Step 3:** `npm run build`. Mong đợi: không lỗi. Các thành phần được kiểm tra trên trình duyệt ở Task 7.
- [ ] **Step 4:** Commit (hỏi trước): `feat: add shared ui components and charts`

---

## Bước 2 — Dashboard phụ huynh: khung và Tổng quan

### Task 7: Khung phụ huynh và màn Tổng quan

**Files:** Create `web/src/parent/ParentLayout.tsx`, `Sidebar.tsx`, `Topbar.tsx`, `ChildPicker.tsx`, `web/src/parent/pages/Overview.tsx`, `TransparencyPreview.tsx`. Modify `App.tsx`.

**Interfaces:**
- Consumes: `getChildDashboard`, `pendingRequests`, `useStore`, các thành phần UI
- Produces: các route con của `/phu-huynh`: `tong-quan`, `tre-em`, `them-thiet-bi`, `yeu-cau`, `quota-lich`, `ung-dung`, `bao-cao`, `nhat-ky`, `chinh-sach`. Chưa có đường dẫn đăng nhập thì cho vào thẳng (đăng nhập thật làm ở Task 18). `ParentLayout` chưa có `sessionUser` thì chuyển sang `/dang-nhap` (bật ở Task 18).

- [ ] **Step 1:** Menu trái giống wireframe. "Cài đặt và đồng thuận" trỏ tới `chinh-sach`. Mục Yêu cầu có huy hiệu bằng `pendingRequests(s).length`. "Đăng xuất" để ở đáy menu.
- [ ] **Step 2:** Tổng quan gồm 4 thẻ số, thẻ "Yêu cầu xin thêm giờ" (Duyệt / Từ chối gọi action thật, có `CommandProgress` ngay dưới), `QuotaRing`, `WeekBars`, bảng ứng dụng dùng nhiều nhất. Nút "Xem như trẻ" mở `Dialog` chứa `TransparencyPreview`. Bản xem trước này dùng lại component Màn hình minh bạch của Task 9; trước khi Task 9 xong thì chỉ để chỗ trống.
- [ ] **Step 3:** Chạy `npm run dev`, mở `/phu-huynh/tong-quan`. Bấm Duyệt thì thấy 3 nấc lệnh chạy, "Còn lại hôm nay" tăng, huy hiệu giảm. Bấm Từ chối thì yêu cầu biến mất. So bố cục với `wireframe/tong-quan-wireframe.png`.
- [ ] **Step 4:** Commit (hỏi trước): `feat: add parent layout and overview page`

---

## Bước 3 — Máy của trẻ: khay hệ thống, xin giờ, minh bạch, công cụ demo

### Task 8: Màn hình Windows giả, khay hệ thống và Xin thêm giờ

**Files:** Create `web/src/child/ChildDesktop.tsx`, `Taskbar.tsx`, `TrayPopup.tsx`, `ChildWindow.tsx`, `windows/RequestTimeWindow.tsx`, `windows/RequestStatusWindow.tsx`. Modify `App.tsx` (route `/may-tre/*`).

**Interfaces:**
- Consumes: `remainingToday`, `usedToday`, `quotaToday`, `nextLock`, action `sendTimeRequest`, `cancelRequest`
- Produces:
  - `ChildWindow { title; onClose; children; width? }`: khung cửa sổ kiểu Windows (thanh tiêu đề có tên app, nút đóng)
  - `useChildDevice(): { device: Device; child: Child }`: thiết bị mặc định là `device-an-pc`

- [ ] **Step 1:** Màn desktop: nền trung tính, thanh tác vụ ở đáy, biểu tượng đồng hồ ở khay (luôn hiện, có `aria-label="Giờ Xanh – đồng hồ"`), giờ lấy từ `state.now`. Bấm biểu tượng thì popup trượt lên từ góc phải dưới, nội dung giống `man-hinh-tre/01`.
- [ ] **Step 2:** "Xin thêm giờ" mở cửa sổ `man-hinh-tre/02`, có ô "Khác…" để nhập số phút (kiểm tra bằng `validateGrantMinutes`). Bấm Gửi thì cửa sổ trạng thái hiện "đang chờ". Khi request đổi `status` (phụ huynh bấm ở tab kia) thì tự đổi sang "được duyệt" hoặc "bị từ chối" (`man-hinh-tre/03`). Đang có yêu cầu chờ thì nút "Xin thêm giờ" bị vô hiệu hóa, kèm dòng giải thích.
- [ ] **Step 3:** Chạy thử hai tab. Dữ liệu mẫu có sẵn 2 yêu cầu xin giờ đang chờ (theo wireframe), nên lúc mở tab A `/may-tre` sẽ thấy trạng thái "đang chờ" của yêu cầu mới nhất. Tab B mở `/phu-huynh/tong-quan`, duyệt yêu cầu 30 phút: tab A chuyển sang "Bố mẹ đã đồng ý" và "Còn lại hôm nay" tăng. Tab B từ chối nốt yêu cầu còn lại. Tab A gửi xin 15 phút, tab B thấy yêu cầu mới xuất hiện ngay.
- [ ] **Step 4:** Commit (hỏi trước): `feat: add simulated child desktop with tray clock and time requests`

### Task 9: Màn hình minh bạch và Công cụ demo

**Files:** Create `web/src/child/windows/TransparencyView.tsx`, `web/src/child/DemoPanel.tsx`. Modify `TransparencyPreview.tsx` (Task 7) để dùng lại `TransparencyView`.

**Interfaces:**
- Consumes: `getChildDashboard`, `parentViewsOfChild`, action `demo*`, `setDeviceOnline`, `reset`
- Produces: `TransparencyView { childId; range: "today" | "7d" }`

- [ ] **Step 1:** `TransparencyView` dựng **chỉ từ `getChildDashboard`**, nội dung theo `man-hinh-tre/06`, có liên kết "Chính sách và quyền của bạn".
- [ ] **Step 2:** `DemoPanel` là một nút nổi có nhãn "Công cụ demo", gấp gọn ở góc trên bên trái. Gồm các nút trong spec 5.4, nút "Mở máy mới để ghép nối" (→ `/may-tre/ghep-noi`), và dòng ghi tài khoản mẫu. Các nút sẽ gọi màn ở Task 17 thì để trạng thái vô hiệu hóa cho tới khi có màn.
- [ ] **Step 3:** Chạy thử: bấm "+15 phút" thì Tổng quan (tab kia) và Màn hình minh bạch cùng tăng 15 phút. Bấm "Xem như trẻ" ở Tổng quan thì số liệu khớp với bên máy trẻ.
- [ ] **Step 4:** Commit (hỏi trước): `feat: add transparency view and demo panel`

---

## Bước 4 — Yêu cầu, Quota và lịch, Ứng dụng và tên miền

### Task 10: Màn Yêu cầu

**Files:** Create `web/src/parent/pages/Requests.tsx`, `RequestCard.tsx`

- [ ] **Step 1:** Tab "Đang chờ (n)" và "Đã xử lý". Bộ lọc gồm Tất cả, Xin thêm giờ, Xin mở ứng dụng, Xin mở trang web, Thu hồi đồng thuận. Mỗi thẻ có ô "Nhắn cho trẻ", nút "Đổi số phút" (ô số kiểm tra bằng `validateGrantMinutes`, lỗi hiện ngay dưới ô), "Từ chối", "Duyệt N phút". Thẻ thu hồi **chỉ có** nút "Xác nhận thu hồi". Tab Đã xử lý hiện `CommandProgress` có "Hủy lệnh" và "Gửi lại" (`quan-ly/08`).
- [ ] **Step 2:** Chạy thử golden path, sau đó nhập "0" và "abc" vào Đổi số phút thì phải thấy lỗi. Cho máy trẻ ngoại tuyến (Công cụ demo) thì lệnh đứng ở "Đã gửi" và có dòng "Chờ máy của An online · lần cuối 19:58".
- [ ] **Step 3:** Commit (hỏi trước): `feat: add requests page`

### Task 11: Quota và lịch tuần

**Files:** Create `web/src/parent/pages/QuotaSchedule.tsx`, `ScheduleEditor.tsx`, `DayTimeline.tsx`

- [ ] **Step 1:** Sửa nháp ngay trên màn, bấm "Lưu thay đổi" thì gọi `savePolicy`. Dòng trạng thái lấy theo lệnh `policy`: "Đã lưu · chờ máy của An online" hoặc "Đã áp dụng". Gồm: chọn "Giống nhau mọi ngày" / "Khác theo ngày", thanh kéo 0–8 giờ theo bước 15 phút; thẻ Hôm nay với nút +15/+30/+1 giờ (`addBonusTime`); "Nhắc trẻ trước N phút"; danh sách khung giờ có Thêm, Sửa, Xóa (Sửa và Thêm mở `Dialog`; chồng giờ thì cảnh báo bằng `isScheduleOverlap`); `DayTimeline` 0h–24h có vạch "Bây giờ".
- [ ] **Step 2:** Chạy thử: đổi T7 từ 5 lên 6 giờ, Lưu, rồi Nhật ký có "Đổi quota". Thêm khung trùng giờ thì thấy cảnh báo. Rời trang khi còn thay đổi chưa lưu thì hỏi xác nhận bằng `Dialog`.
- [ ] **Step 3:** Commit (hỏi trước): `feat: add quota and weekly schedule page`

### Task 12: Ứng dụng và tên miền

**Files:** Create `web/src/parent/pages/AppsDomains.tsx`. Thêm vào `validation.ts`: `validateDomain(v: string, existing: string[]): string | null`. Test bổ sung vào `reducer.test.ts`:
```ts
expect(validateDomain("game.example", [])).toBeNull();
expect(validateDomain("https://Game.Example/abc", [])).toBeNull();   // tự chuẩn hóa thành game.example
expect(validateDomain("khong hop le", [])).toBe("Tên miền không hợp lệ.");
expect(validateDomain("game-online.example", ["game-online.example"])).toBe("Tên miền đã có trong danh sách.");
```
- [ ] **Step 1:** Viết test cho `validateDomain`, chạy để thấy FAIL, viết hàm (cùng `normalizeDomain(v): string`), chạy lại để PASS.
- [ ] **Step 2:** Bảng ứng dụng có ô tìm kiếm, bộ lọc Tất cả / Bị chặn / Giới hạn, và nút 3 trạng thái Cho phép / Giới hạn / Chặn. Chọn Giới hạn thì hiện ô phút, không cho vượt quota ngày. Có dòng "Ứng dụng mới cài". Phần tên miền có chế độ Chặn danh sách / Chỉ cho phép, nút Thêm và nút xóa từng tên miền (có `aria-label`). Bấm "Lưu thay đổi" thì gọi `savePolicy`.
- [ ] **Step 3:** Chạy thử, sau đó commit (hỏi trước): `feat: add apps and domains page`

---

## Bước 5 — Trẻ em và thiết bị, ghép nối, xóa dữ liệu

### Task 13: Trẻ em và thiết bị, Xóa toàn bộ dữ liệu

**Files:** Create `web/src/parent/pages/ChildrenDevices.tsx`, `DeleteDataDialog.tsx`, `DeletionProgress.tsx`

- [ ] **Step 1:** Mỗi trẻ một thẻ (`quan-ly/03`). Trạng thái thiết bị dùng Badge: Đang kết nối (accent), Ngoại tuyến (warning), Đã gỡ app / Đã thu hồi (neutral), Chờ trẻ đồng ý (warning) kèm nút "Xem mã ghép nối". Có "Xóa khỏi danh sách" cho máy đã gỡ, và nút "Sửa" mở `Dialog` để đổi tên hoặc năm sinh.
- [ ] **Step 2:** "Xóa toàn bộ dữ liệu" mở hộp thoại theo nội dung `quan-ly/09`, nút đỏ. Xác nhận thì hiện `DeletionProgress` theo `quan-ly/10`: dòng máy chủ xong ngay, dòng máy trẻ dùng `CommandProgress`.
- [ ] **Step 3:** Chạy thử: xóa dữ liệu Bé An khi máy online thì Báo cáo trống, còn Màn hình minh bạch hiện dòng "Bố mẹ xóa toàn bộ dữ liệu của bạn". Thử lại khi máy offline thì lệnh đứng chờ, bật online lại thì lệnh chạy tiếp.
- [ ] **Step 4:** Commit (hỏi trước): `feat: add children and devices page with data deletion`

### Task 14: Thêm thiết bị và ghép nối với máy trẻ

**Files:** Create `web/src/parent/pages/AddDevice.tsx` (4 bước dùng `Stepper`), `web/src/child/PairingFlow.tsx` (route `/may-tre/ghep-noi`). Test bổ sung vào `reducer.test.ts`:
```ts
let p = reducer(createSeed(), { type: "startPairing", childName: "Bé Na", birthYear: 2017, deviceName: "Máy của Na", os: "Windows 11" });
expect(p.pairing).toMatchObject({ state: "waiting" }); expect(p.pairing!.code).toMatch(/^\d{6}$/);
expect(reducer(p, { type: "enterPairingCode", code: "000000" }).pairing!.error).toBe("Mã không đúng. Kiểm tra lại với bố mẹ.");
p = reducer(p, { type: "enterPairingCode", code: p.pairing!.code });
p = reducer(p, { type: "childConsent", agree: true });
expect(p.devices.at(-1)).toMatchObject({ status: "online" }); expect(p.devices.at(-1)!.consent.childAt).toBeDefined();
const late = { ...p, pairing: { ...p.pairing!, state: "waiting" as const, expiresAt: "2026-10-22T20:00:00" } };
expect(reducer(late, { type: "enterPairingCode", code: late.pairing.code }).pairing!.error).toBe("Mã đã hết hạn. Nhờ bố mẹ tạo mã mới.");
```
- [ ] **Step 1:** Viết test, chạy thấy FAIL, viết phần reducer ghép nối, chạy lại thấy PASS.
- [ ] **Step 2:** Màn phụ huynh: Bước 1 là form thông tin trẻ (kiểm tra tên không trống, năm sinh 2005–2022). Bước 2 là đồng thuận (nút "Tôi đồng ý, tạo mã ghép nối" bị vô hiệu cho tới khi tích ô đồng ý). Bước 3 hiện mã dạng `483 915`, đếm ngược theo `expiresAt`, có nút Sao chép mã và Tạo mã mới, cùng danh sách trạng thái tự đổi khi tab trẻ nhập mã hoặc đồng ý. Bước 4 là Hoàn tất. Trẻ không đồng ý thì Bước 3 hiện "Trẻ chưa đồng ý" kèm nút Tạo mã mới.
- [ ] **Step 3:** Màn trẻ: ô nhập 6 số, sau đó hiện màn đồng thuận `them-thiet-bi/04` (nút "Mình đồng ý" bị vô hiệu cho tới khi tích "Mình đã đọc và hiểu"), rồi tới thông báo hoàn tất.
- [ ] **Step 4:** Chạy thử hai tab trọn luồng, sau đó commit (hỏi trước): `feat: add device pairing flow on both sides`

---

## Bước 6 — Báo cáo, Nhật ký, Chính sách, màn chặn và nhắc

### Task 15: Báo cáo và Nhật ký truy cập

**Files:** Create `web/src/parent/pages/Reports.tsx`, `AuditLog.tsx`

- [ ] **Step 1:** Báo cáo có Segmented 7 / 30 ngày, 4 thẻ số, `StackedBars` theo nhóm kèm vạch quota, danh sách theo nhóm, tên miền vào nhiều nhất, lịch sử yêu cầu. Chưa có dữ liệu thì hiện `EmptyState` theo `quan-ly/07`. Mở màn thì `dispatch(logView "Báo cáo")`, mỗi lần mount ghi một lần.
- [ ] **Step 2:** Nhật ký có bộ lọc Tất cả / Phụ huynh / Trẻ / Hệ thống, bảng 4 cột, phân trang 10 dòng mỗi trang (Trước / Sau, "Trang x / y"). Mở màn thì ghi `logView "Nhật ký truy cập"`.
- [ ] **Step 3:** Chạy thử, sau đó commit (hỏi trước): `feat: add reports and audit log pages`

### Task 16: Chính sách hai bên, thu hồi và gỡ app

**Files:** Create `web/src/parent/pages/Policy.tsx`, `web/src/child/windows/ChildPolicyWindow.tsx`, `web/src/content/policy.ts` (nội dung chung cho hai bên)

- [ ] **Step 1:** `policy.ts` chứa danh sách "dữ liệu thu thập", "không thu thập", quyền, thời hạn 90 ngày. Hai màn đều đọc từ đây, với hai cách xưng hô khác nhau. Trang phụ huynh có mục lục bên trái, bấm thì cuộn tới mục, có nút "Thu hồi đồng thuận" và "Gỡ thiết bị" (có `Dialog` xác nhận), cùng Lịch sử đồng thuận lấy từ `device.consent`.
- [ ] **Step 2:** Cửa sổ Chính sách của trẻ (`chinh-sach/02`): nút "Gửi yêu cầu thu hồi" mở `Dialog` có ô lời nhắn rồi gọi `sendRevokeRequest`. Nút "Gỡ app" mở `Dialog` xác nhận rồi gọi `uninstallApp`. Sau khi gỡ, desktop không còn biểu tượng khay và có thông báo "Giờ Xanh đã được gỡ khỏi máy này" kèm nút "Đặt lại dữ liệu mẫu".
- [ ] **Step 3:** Chạy thử: trẻ gửi thu hồi, phụ huynh chỉ thấy "Xác nhận thu hồi", bấm xong thì máy hiện "Đã thu hồi" và Công cụ demo không cộng giờ được nữa.
- [ ] **Step 4:** Commit (hỏi trước): `feat: add policy screens with revoke and uninstall`

### Task 17: Các màn chặn và nhắc của trẻ

**Files:** Create trong `web/src/child/windows/`: `TimeUpScreen.tsx`, `AppBlockedWindow.tsx`, `SiteBlockedWindow.tsx`, `ReminderToast.tsx`

- [ ] **Step 1:** `remainingToday === 0` thì hiện `TimeUpScreen` toàn màn hình (`man-hinh-tre/04`), từ đó vẫn mở được Xin thêm giờ và Màn hình minh bạch. Lời nhắc hiện khi `now` cách `nextLock` không quá `reminderMinutes`, hoặc khi `remaining <= reminderMinutes` (`man-hinh-tre/08`). Ứng dụng bị chặn (`05`) dùng `activeAppBlock`, nút "Xin mở ứng dụng này" gọi `sendAppRequest`. Trang web bị chặn (`07`) có nút "Xin phép mở trang" gọi `sendSiteRequest`.
- [ ] **Step 2:** Bật các nút tương ứng trong Công cụ demo. Chạy thử từng màn, sau đó commit (hỏi trước): `feat: add child block, time-up and reminder screens`

---

## Bước 7 — Tài khoản

### Task 18: Đăng ký, đăng nhập, Google, quên mật khẩu

**Files:** Create `web/src/auth/AuthLayout.tsx` và trong `web/src/auth/pages/`: `Register.tsx`, `Login.tsx`, `GoogleChooser.tsx` (Dialog), `GoogleCreateConfirm.tsx` (Dialog), `ForgotPassword.tsx`, `VerifyCode.tsx`, `ResetPassword.tsx`. Thêm vào `validation.ts`: `validateRegister(f: { phone; username; password; confirm }, accounts: Account[]): Partial<Record<"phone" | "username" | "password" | "confirm", string>>` và `findAccount(id: string, accounts): Account | undefined`. Test:
```ts
const acc = createSeed().accounts;
expect(validateRegister({ phone: "09123", username: "an.me", password: "matkhau1", confirm: "khac" }, acc))
  .toEqual({ phone: "Số điện thoại không hợp lệ.", username: "Tên đăng nhập đã được dùng.", confirm: "Mật khẩu nhập lại chưa khớp." });
expect(validateRegister({ phone: "0987654321", username: "12345", password: "matkhau1", confirm: "matkhau1" }, acc).username)
  .toBe("Tên đăng nhập cần có ít nhất một chữ cái.");
expect(validateRegister({ phone: "0987654321", username: "be.na", password: "123", confirm: "123" }, acc).password)
  .toBe("Mật khẩu cần ít nhất 8 ký tự.");
expect(findAccount("0912 345 678", acc)?.username).toBe("an.me");
```
- [ ] **Step 1:** Viết test, chạy thấy FAIL, viết hàm, chạy lại thấy PASS.
- [ ] **Step 2:** Viết các màn theo `dang-ky-dang-nhap/01–10`. Nút gửi khi đang xử lý thì có `loading` khoảng 700ms ("Đang tạo tài khoản…"). Đăng nhập sai thì hiện hộp lỗi trên form. Google: tài khoản mới thì hiện hộp "Tạo tài khoản bằng Google này?" rồi sang `/phu-huynh/them-thiet-bi`; tài khoản đã có thì sang Tổng quan. Mã xác minh gồm 6 ô, tự nhảy sang ô kế tiếp, dán được cả 6 số, đếm ngược "Gửi lại mã sau 00:45".
- [ ] **Step 3:** Bật chặn đăng nhập ở `ParentLayout`. "Đăng xuất" gọi `logout` rồi về `/dang-nhap`.
- [ ] **Step 4:** Chạy thử tất cả lỗi trong `02` và `04`, luồng Google, luồng quên mật khẩu. Sau đó commit (hỏi trước): `feat: add sign-up, sign-in and password reset screens`

---

## Bước 8 — Rà soát độ hoàn thiện và chạy thử

### Task 19: Rà soát và kiểm tra cuối

- [ ] **Step 1:** Gọi skill `emil-design-eng` để rà toàn bộ: chuyển động, trạng thái hover/focus/active, khoảng cách, chữ. Sửa những gì nó chỉ ra.
- [ ] **Step 2:** Chạy `npm test` và `npm run build`. Mong đợi: tất cả PASS, không lỗi.
- [ ] **Step 3:** Chạy thử trên trình duyệt ở cỡ 1280×800 và 1440×900. Đi hết golden path: đăng nhập → Tổng quan → trẻ xin giờ → duyệt → đồng hồ tăng → xem Báo cáo → trẻ thấy "Bố mẹ xem Báo cáo". Sau đó kiểm tra các trường hợp biên trong spec mục 7 và 5 mục Review Focus. Đi bằng phím Tab qua một màn mỗi vùng. Bật `prefers-reduced-motion` thì không còn chuyển động.
- [ ] **Step 4:** Ghi tóm tắt cho người dùng (Quy định 3) rồi hỏi có muốn commit / push / mở PR không.
