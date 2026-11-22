import { BookOpen, CalendarDays, Moon, Plus, TriangleAlert } from 'lucide-react'
import { useState } from 'react'
import type { CSSProperties } from 'react'
import { GroupBar } from '../../components/charts/GroupBar.tsx'
import { Badge } from '../../components/ui/Badge.tsx'
import { Button } from '../../components/ui/Button.tsx'
import { Card } from '../../components/ui/Card.tsx'
import { CommandProgress } from '../../components/ui/CommandProgress.tsx'
import { Dialog } from '../../components/ui/Dialog.tsx'
import { EmptyState } from '../../components/ui/EmptyState.tsx'
import { Segmented } from '../../components/ui/Segmented.tsx'
import { nextId } from '../../data/reducer.ts'
import { isScheduleOverlap } from '../../data/schedule.ts'
import { getChildDashboard, groupUsedToday, isDeviceActive, primaryDevice } from '../../data/selectors.ts'
import type { AppEntry, AppGroup, Policy, Schedule } from '../../data/types.ts'
import { useStore } from '../../data/useStore.ts'
import { cn } from '../../lib/cn.ts'
import { DAY_KEYS, DAY_NAMES, dayKeyOf, formatDuration, formatWhen } from '../../lib/time.ts'
import type { DayKey } from '../../lib/time.ts'
import { describePolicyStatus } from '../policyStatus.ts'
import { Topbar } from '../Topbar.tsx'
import { useDraftPolicy } from '../useDraftPolicy.tsx'
import { DayDots } from './DayDots.tsx'
import { DayTimeline } from './DayTimeline.tsx'
import { ScheduleEditor } from './ScheduleEditor.tsx'
import { WeekGrid } from './WeekGrid.tsx'

/** Phần của chính sách mà màn này sửa. Ứng dụng và tên miền do màn khác lo, nên không nằm trong bản nháp. */
type Draft = Pick<Policy, 'quotaMode' | 'dailyQuota' | 'reminderMinutes' | 'schedules' | 'groupBudgets' | 'quotaFreeGroups'>

const pick = (p: Policy): Draft => ({
  quotaMode: p.quotaMode,
  dailyQuota: p.dailyQuota,
  reminderMinutes: p.reminderMinutes,
  schedules: p.schedules,
  groupBudgets: p.groupBudgets ?? {},
  quotaFreeGroups: p.quotaFreeGroups ?? [],
})

/** Nhóm hay đặt ngân sách nhất luôn hiện; các nhóm khác hiện khi đã có ứng dụng thuộc nhóm đó. */
const BUDGET_GROUPS: AppGroup[] = ['Trò chơi', 'Giải trí', 'Học tập', 'Liên lạc', 'Sáng tạo', 'Công cụ']

const QUOTA_STEP = 15
const QUOTA_MAX = 480
const REMINDER_OPTIONS = [5, 10, 15, 30]
const BONUS_OPTIONS = [
  { value: 15, label: '+15 phút' },
  { value: 30, label: '+30 phút' },
  { value: 60, label: '+1 giờ' },
]

export default function QuotaSchedule() {
  const { state } = useStore()
  const child = state.children.find((c) => c.id === state.selectedChildId) ?? state.children[0]
  const policy = child && state.policies[child.id]
  const draft = useDraftPolicy(pick)

  if (!child || !policy) {
    return (
      <>
        <Topbar title="Quota và lịch tuần" />
        <Card>
          <EmptyState icon={CalendarDays} title="Chưa có trẻ nào">
            Thêm máy của trẻ trước, rồi bạn đặt quota và lịch tuần ở đây.
          </EmptyState>
        </Card>
      </>
    )
  }

  return (
    <>
      <Editor
        key={child.id}
        childId={child.id}
        policy={policy}
        view={draft.viewOf(child.id, policy)}
        dirty={draft.isDirty(child.id, policy)}
        onChange={(next) => draft.setDraft(child.id, policy, next)}
        onDiscard={() => draft.setDraft(child.id, policy, undefined)}
      />
      {draft.dialog}
    </>
  )
}

type EditorProps = {
  childId: string
  policy: Policy
  view: Draft
  dirty: boolean
  onChange: (next: Draft) => void
  onDiscard: () => void
}

function Editor({ childId, policy, view, dirty, onChange, onDiscard }: EditorProps) {
  const { state, dispatch } = useStore()
  const [editing, setEditing] = useState<Schedule | 'new' | null>(null)
  const [deleting, setDeleting] = useState<Schedule | null>(null)
  const [bonus, setBonus] = useState(30)
  const [bonusSent, setBonusSent] = useState(false)

  const today = dayKeyOf(state.now)
  const dash = getChildDashboard(state, childId)
  const device = primaryDevice(state, childId)
  const patch = (p: Partial<Draft>) => onChange({ ...view, ...p })

  // ---- quota ----
  const setQuota = (day: DayKey, minutes: number) =>
    patch({
      dailyQuota:
        view.quotaMode === 'same'
          ? Object.fromEntries(DAY_KEYS.map((d) => [d, minutes])) as Record<DayKey, number>
          : { ...view.dailyQuota, [day]: minutes },
    })
  const setMode = (mode: Policy['quotaMode']) =>
    patch({
      quotaMode: mode,
      dailyQuota: mode === 'same' ? (Object.fromEntries(DAY_KEYS.map((d) => [d, view.dailyQuota[today]])) as Record<DayKey, number>) : view.dailyQuota,
    })

  // Kiểu "giống nhau" chỉ có một thanh kéo; kiểu "khác theo ngày" có bảy thanh, hôm nay được tô nền.
  const rows =
    view.quotaMode === 'same'
      ? [{ day: today, label: 'Mọi ngày', highlight: false }]
      : DAY_KEYS.map((d) => ({ day: d, label: d === today ? `${d} (hôm nay)` : d, highlight: d === today }))

  // ---- lưu ----
  const save = () => {
    const latest = state.policies[childId] ?? policy
    const kept = new Set(view.schedules.map((s) => s.id))
    // Khung giờ bị xóa thì ứng dụng từng gắn với nó không còn bị chặn theo giờ nữa.
    const apps = latest.apps.map((a): AppEntry => {
      if (!a.blockedBy || kept.has(a.blockedBy)) return a
      const { blockedBy: _gone, ...rest } = a
      return rest
    })
    dispatch({ type: 'savePolicy', childId, policy: { ...latest, ...view, apps } })
    onDiscard()
  }

  const status = describePolicyStatus(state, childId, dirty)

  const bonusCommand = device
    ? state.commands.filter((c) => c.deviceId === device.id && c.kind === 'grant-time' && !c.requestId).at(-1)
    : undefined

  const overlapOf = (s: Schedule) => view.schedules.filter((o) => o.id !== s.id && isScheduleOverlap(s, o))
  const todayQuota = dash.quota
  const todayByGroup = dash.last7.at(-1)?.byGroup ?? { 'Trò chơi': 0, 'Học tập': 0, 'Giải trí': 0, Khác: 0 }

  return (
    <>
      <Topbar
        title="Quota và lịch tuần"
        actions={
          <>
            <Badge tone={status.tone} dot>
              {status.text}
            </Badge>
            {dirty && <Button variant="ghost" onClick={onDiscard}>Hoàn tác</Button>}
            <Button variant="primary" disabled={!dirty} onClick={save}>
              Lưu thay đổi
            </Button>
          </>
        }
      />

      <div className="flex flex-wrap items-stretch gap-4">
        <Card
          title="Quota mỗi ngày"
          className="flex-[1.7_1_520px]"
          action={
            <Segmented
              aria-label="Kiểu quota"
              value={view.quotaMode}
              onChange={setMode}
              options={[
                { value: 'same', label: 'Giống nhau mọi ngày' },
                { value: 'per-day', label: 'Khác theo ngày' },
              ]}
            />
          }
        >
          <div className="flex flex-col">
            {rows.map((row, i) => (
              <div
                key={row.day}
                // Đường kẻ mảnh giữa các hàng (như danh sách tên miền); hàng được tô nền và hàng đứng ngay sau nó thì không kẻ.
                className={cn(
                  'quota-row grid grid-cols-[110px_minmax(0,1fr)_104px] items-center gap-3.5 border-t border-line px-2.5 py-2',
                  row.highlight && 'rounded-control border-t-transparent bg-primary-soft',
                  (i === 0 || rows[i - 1]?.highlight) && 'border-t-transparent',
                )}
              >
                <label htmlFor={`quota-${row.day}`} className={cn('text-sm', row.highlight ? 'font-bold' : 'text-muted')}>
                  {row.label}
                </label>
                <input
                  id={`quota-${row.day}`}
                  type="range"
                  min={0}
                  max={QUOTA_MAX}
                  step={QUOTA_STEP}
                  value={view.dailyQuota[row.day]}
                  aria-valuetext={formatDuration(view.dailyQuota[row.day])}
                  onChange={(e) => setQuota(row.day, Number(e.target.value))}
                  className="quota-range"
                  style={{ '--r': view.dailyQuota[row.day] / QUOTA_MAX } as CSSProperties}
                />
                <b className="text-right text-sm whitespace-nowrap tabular-nums">{formatDuration(view.dailyQuota[row.day])}</b>
              </div>
            ))}
            <div className="grid grid-cols-[110px_minmax(0,1fr)_104px] gap-3.5 px-2.5 text-xs text-faint" aria-hidden>
              <span />
              <span className="flex justify-between">
                <span>0 giờ</span>
                <span>8 giờ</span>
              </span>
            </div>
          </div>
        </Card>

        <Card title={`Hôm nay · ${DAY_NAMES[today]}`} className="flex flex-[1_1_300px] flex-col gap-3.5">
          <div className="flex justify-between text-sm">
            <span className="text-muted">Quota (đã gồm giờ được cho thêm)</span>
            <b className="tabular-nums">{formatDuration(todayQuota)}</b>
          </div>
          <div className="flex justify-between text-sm">
            <span className="text-muted">Đã dùng</span>
            <b className="tabular-nums">{formatDuration(dash.used)}</b>
          </div>
          <GroupBar byGroup={todayByGroup} total={todayQuota} />

          <div className="flex flex-1 flex-col gap-3 border-t border-line pt-3.5">
            <b className="text-sm">Cho thêm giờ hôm nay</b>
            <Segmented variant="pills" aria-label="Số phút cho thêm" value={bonus} onChange={setBonus} options={BONUS_OPTIONS} />
            <Button
              variant="primary"
              className="mt-auto w-full"
              disabled={!device || !isDeviceActive(device)}
              onClick={() => {
                dispatch({ type: 'addBonusTime', childId, minutes: bonus })
                setBonusSent(true)
              }}
            >
              Cho thêm {formatDuration(bonus)}
            </Button>
            {!device && <p className="text-xs text-faint">Cần có máy đang hoạt động mới cho thêm giờ được.</p>}
            {bonusSent && bonusCommand && (
              <CommandProgress
                command={bonusCommand}
                deviceOffline={device?.status === 'offline'}
                deviceLastSeen={device?.lastSeen ? formatWhen(device.lastSeen, state.now) : undefined}
                onCancel={() => dispatch({ type: 'cancelCommand', commandId: bonusCommand.id })}
                onRetry={() => dispatch({ type: 'retryCommand', commandId: bonusCommand.id })}
              />
            )}
          </div>
        </Card>
      </div>

      <GroupBudgetCard childId={childId} apps={policy.apps} view={view} onPatch={patch} />

      <Card className="flex flex-col gap-3">
        <div className="flex flex-wrap items-center gap-x-4 gap-y-3">
          <h2 className="text-base font-semibold">Lịch tuần</h2>
          <label className="flex items-center gap-2 text-sm text-muted">
            <input
              type="checkbox"
              checked={view.reminderMinutes > 0}
              onChange={(e) => patch({ reminderMinutes: e.target.checked ? 10 : 0 })}
              className="size-[18px] accent-primary"
            />
            Nhắc trẻ trước
          </label>
          <select
            aria-label="Nhắc trước bao nhiêu phút"
            value={view.reminderMinutes || 10}
            disabled={view.reminderMinutes === 0}
            onChange={(e) => patch({ reminderMinutes: Number(e.target.value) })}
            className="h-10 rounded-control border border-axis bg-surface px-3 text-sm font-semibold disabled:bg-gray-soft disabled:text-faint"
          >
            {REMINDER_OPTIONS.map((m) => (
              <option key={m} value={m}>
                {m} phút
              </option>
            ))}
          </select>
          <span className="text-sm text-muted">khi sắp hết quota hoặc tới giờ khóa</span>
          <Button size="sm" icon={Plus} className="ml-auto" onClick={() => setEditing('new')}>
            Thêm khung giờ
          </Button>
        </div>

        <div className="border-t border-line pt-3.5">
          <div className="mb-3 flex flex-wrap items-baseline gap-x-4 gap-y-1">
            <b className="text-sm">Ma trận cả tuần (mỗi ô là 30 phút)</b>
            <span className="text-xs text-faint">Bấm một ô để khóa hoặc mở; kéo chuột để tô nhiều ô. Danh sách khung giờ bên dưới tự cập nhật.</span>
          </div>
          <WeekGrid schedules={view.schedules} onChange={(next) => patch({ schedules: next })} />
        </div>

        {view.schedules.length === 0 ? (
          <EmptyState icon={Moon} title="Chưa có khung giờ nào">
            Thêm giờ ngủ hoặc giờ học để máy tự khóa, tự chặn trò chơi đúng lúc.
          </EmptyState>
        ) : (
          <ul className="flex flex-col gap-3">
            {view.schedules.map((s) => {
              const overlaps = overlapOf(s)
              const lock = s.kind === 'lock'
              return (
                <li key={s.id} className="flex flex-wrap items-center gap-x-4 gap-y-3 rounded-xl border border-line bg-surface px-4 py-3">
                  <span className={cn('grid size-9 shrink-0 place-items-center rounded-control', lock ? 'bg-blue-soft text-blue-ink' : 'bg-yellow-soft text-yellow-ink')}>
                    {lock ? <Moon className="size-[18px]" aria-hidden /> : <BookOpen className="size-[18px]" aria-hidden />}
                  </span>
                  <div className="w-[200px]">
                    <b className="block text-[15px] font-semibold">{s.name}</b>
                    <span className="text-[13px] text-muted">{lock ? 'Khóa máy' : 'Chặn trò chơi'}</span>
                  </div>
                  <span className="w-[140px] text-[15px] font-bold tabular-nums">
                    {s.from} → {s.to}
                  </span>
                  <div className="min-w-[280px] flex-1">
                    <DayDots days={s.days} tone={lock ? 'lock' : 'study'} />
                    {overlaps.length > 0 && (
                      <p className="mt-2 flex items-center gap-1.5 text-xs font-semibold text-warning">
                        <TriangleAlert className="size-3.5 shrink-0" aria-hidden />
                        Chồng giờ với {overlaps.map((o) => `“${o.name}”`).join(', ')}
                      </p>
                    )}
                  </div>
                  <div className="flex gap-2">
                    <Button size="sm" onClick={() => setEditing(s)}>
                      Sửa
                    </Button>
                    <Button size="sm" onClick={() => setDeleting(s)}>
                      Xóa
                    </Button>
                  </div>
                </li>
              )
            })}
          </ul>
        )}

        <div className="mt-1 border-t border-line pt-3.5">
          <div className="mb-9 flex flex-wrap items-baseline gap-x-4 gap-y-1.5">
            <b className="text-sm">Hôm nay ({DAY_NAMES[today]}) sẽ như thế này</b>
            <span className="text-xs text-faint">Máy chỉ dùng được khi còn quota và ngoài giờ khóa. Khung giờ chồng nhau sẽ bị cảnh báo.</span>
          </div>
          <DayTimeline schedules={view.schedules} day={today} now={state.now} />
        </div>
      </Card>

      {editing !== null && (
        <ScheduleEditor
          initial={editing === 'new' ? null : editing}
          existing={view.schedules}
          onClose={() => setEditing(null)}
          onSave={(fields) => {
            if (editing === 'new') {
              patch({ schedules: [...view.schedules, { id: nextId('sch', view.schedules), ...fields }] })
            } else {
              patch({ schedules: view.schedules.map((s) => (s.id === editing.id ? { ...s, ...fields } : s)) })
            }
            setEditing(null)
          }}
        />
      )}

      <Dialog
        open={deleting !== null}
        onClose={() => setDeleting(null)}
        title="Xóa khung giờ này?"
        footer={
          <>
            <Button onClick={() => setDeleting(null)}>Giữ lại</Button>
            <Button
              variant="danger"
              onClick={() => {
                if (deleting) patch({ schedules: view.schedules.filter((s) => s.id !== deleting.id) })
                setDeleting(null)
              }}
            >
              Xóa khung giờ
            </Button>
          </>
        }
      >
        “{deleting?.name}” sẽ bị xóa khỏi bản nháp. Các ứng dụng đang chặn theo khung giờ này sẽ không còn bị chặn theo giờ sau khi bạn lưu.
      </Dialog>
    </>
  )
}

/**
 * Ngân sách theo nhóm ứng dụng (đề F1.6): mỗi nhóm một bộ đếm riêng trong ngày (vd trò chơi 45 phút), độc lập với quota chung;
 * nhóm "không tính vào quota" (vd học tập) vẫn dùng được khi đã hết giờ. Giờ khóa máy và "Khóa ngay" vẫn áp dụng cho mọi nhóm.
 */
function GroupBudgetCard({ childId, apps, view, onPatch }: { childId: string; apps: AppEntry[]; view: Draft; onPatch: (p: Partial<Draft>) => void }) {
  const { state } = useStore()
  const budgets = view.groupBudgets ?? {}
  const free = view.quotaFreeGroups ?? []
  const groups = BUDGET_GROUPS.filter((g) => g === 'Trò chơi' || g === 'Học tập' || apps.some((a) => a.group === g))
  const setBudget = (group: AppGroup, minutes: number | undefined) => {
    const { [group]: _old, ...rest } = budgets
    onPatch({ groupBudgets: minutes === undefined ? rest : { ...rest, [group]: minutes } })
  }
  const toggleFree = (group: AppGroup) =>
    onPatch({ quotaFreeGroups: free.includes(group) ? free.filter((g) => g !== group) : [...free, group] })

  return (
    <Card title="Ngân sách theo nhóm ứng dụng">
      <p className="mb-3 text-sm text-muted">
        Mỗi nhóm có bộ đếm riêng trong ngày, độc lập với quota chung. Nhóm “không tính vào quota” vẫn dùng được khi đã hết giờ; giờ khóa máy vẫn áp dụng.
      </p>
      <ul className="flex flex-col">
        {groups.map((group) => {
          const budget = budgets[group]
          const used = groupUsedToday(state, childId, group)
          const count = apps.filter((a) => a.group === group).length
          return (
            <li key={group} className="flex flex-wrap items-center gap-x-4 gap-y-2 border-t border-line py-3 first:border-t-0">
              <div className="min-w-0 flex-[1_1_160px]">
                <p className="text-sm font-semibold">{group}</p>
                <p className="text-xs text-faint">
                  {count} ứng dụng · hôm nay {formatDuration(used)}
                  {budget !== undefined && ` / ${formatDuration(budget)}`}
                </p>
              </div>
              <label className="flex items-center gap-2 text-sm">
                <input
                  type="checkbox"
                  className="size-[18px] accent-primary"
                  checked={budget !== undefined}
                  onChange={(e) => setBudget(group, e.target.checked ? 45 : undefined)}
                />
                Giới hạn riêng
              </label>
              {budget !== undefined && (
                <label className="flex items-center gap-2 text-sm">
                  <span className="sr-only">Số phút mỗi ngày cho nhóm {group}</span>
                  <input
                    type="number"
                    inputMode="numeric"
                    min={5}
                    max={1440}
                    step={5}
                    value={budget}
                    onChange={(e) => setBudget(group, Math.min(1440, Math.max(5, Number(e.target.value) || 5)))}
                    className="h-10 w-20 rounded-control border border-axis bg-surface px-2.5 text-right tabular-nums"
                  />
                  phút/ngày
                </label>
              )}
              <label className="flex items-center gap-2 text-sm">
                <input type="checkbox" className="size-[18px] accent-primary" checked={free.includes(group)} onChange={() => toggleFree(group)} />
                Không tính vào quota
              </label>
            </li>
          )
        })}
      </ul>
    </Card>
  )
}
