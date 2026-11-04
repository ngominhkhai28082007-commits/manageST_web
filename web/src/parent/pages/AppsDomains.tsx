import { LayoutGrid, Plus, Search, Trash2 } from 'lucide-react'
import { useState } from 'react'
import { Badge } from '../../components/ui/Badge.tsx'
import { Button } from '../../components/ui/Button.tsx'
import { Card } from '../../components/ui/Card.tsx'
import { EmptyState } from '../../components/ui/EmptyState.tsx'
import { Segmented } from '../../components/ui/Segmented.tsx'
import { TextField } from '../../components/ui/TextField.tsx'
import type { AppEntry, Policy } from '../../data/types.ts'
import { digitsOnly, normalizeDomain, validateAppLimit, validateDomain } from '../../data/validation.ts'
import { useStore } from '../../data/useStore.ts'
import { groupStyleOf } from '../../lib/appGroup.ts'
import { cn } from '../../lib/cn.ts'
import { dayKeyOf, formatDuration } from '../../lib/time.ts'
import { describePolicyStatus } from '../policyStatus.ts'
import { Topbar } from '../Topbar.tsx'
import { useDraftPolicy } from '../useDraftPolicy.tsx'

/** Phần của chính sách mà màn này sửa. Quota và lịch tuần do màn khác lo. */
type Draft = Pick<Policy, 'apps' | 'notifyNewApps' | 'domainMode' | 'domains'>

const pick = (p: Policy): Draft => ({ apps: p.apps, notifyNewApps: p.notifyNewApps, domainMode: p.domainMode, domains: p.domains })

const NewAppIcon = groupStyleOf('Chưa phân loại').icon

type Rule = AppEntry['rule']
type Filter = 'all' | 'block' | 'limit'

const RULE_LABEL: Record<Rule, string> = { allow: 'Cho phép', limit: 'Giới hạn', block: 'Chặn' }
const RULE_ACTIVE: Record<Rule, string> = {
  allow: 'bg-accent text-white font-semibold',
  limit: 'bg-yellow-bright text-yellow-ink font-semibold',
  block: 'bg-danger-solid text-white font-semibold',
}

/** Bỏ dấu và viết thường để tìm "tro choi" ra "Trò chơi". */
const fold = (s: string): string =>
  s
    .normalize('NFD')
    .replace(/\p{Diacritic}/gu, '')
    .replace(/đ/g, 'd')
    .toLowerCase()

export default function AppsDomains() {
  const { state } = useStore()
  const child = state.children.find((c) => c.id === state.selectedChildId) ?? state.children[0]
  const policy = child && state.policies[child.id]
  const draft = useDraftPolicy(pick)

  if (!child || !policy) {
    return (
      <>
        <Topbar title="Ứng dụng và tên miền" />
        <Card>
          <EmptyState icon={LayoutGrid} title="Chưa có trẻ nào">
            Thêm máy của trẻ trước, rồi bạn chọn ứng dụng và tên miền được dùng ở đây.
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
  const [query, setQuery] = useState('')
  const [filter, setFilter] = useState<Filter>('all')
  const [domainText, setDomainText] = useState('')
  const [domainError, setDomainError] = useState<string | undefined>()

  const today = dayKeyOf(state.now)
  const dailyQuota = policy.dailyQuota[today]
  const patch = (p: Partial<Draft>) => onChange({ ...view, ...p })
  const status = describePolicyStatus(state, childId, dirty)

  const scheduleName = (id: string | undefined) => policy.schedules.find((s) => s.id === id)?.name

  // ---- ứng dụng ----
  const updateApp = (id: string, next: Partial<AppEntry>) =>
    patch({ apps: view.apps.map((a) => (a.id === id ? { ...a, ...next } : a)) })
  const setRule = (app: AppEntry, rule: Rule) => {
    if (rule === app.rule) return
    if (rule === 'limit') {
      updateApp(app.id, { rule, limitMinutes: Math.min(app.limitMinutes ?? 30, Math.max(dailyQuota, 1)) })
    } else {
      const { limitMinutes: _gone, ...rest } = app
      patch({ apps: view.apps.map((a) => (a.id === app.id ? { ...rest, rule } : a)) })
    }
  }

  const limitErrors = view.apps
    .filter((a) => a.rule === 'limit')
    .map((a) => ({ id: a.id, error: validateAppLimit(String(a.limitMinutes ?? ''), dailyQuota) }))
    .filter((e) => e.error !== null)
  const errorOf = (id: string) => limitErrors.find((e) => e.id === id)?.error ?? undefined

  const q = fold(query.trim())
  const visible = view.apps.filter(
    (a) => (filter === 'all' || a.rule === filter) && (q === '' || fold(a.name).includes(q)) && !a.isNew,
  )
  const newApps = view.apps.filter(
    (a) => a.isNew && (filter === 'all' || a.rule === filter) && (q === '' || fold(a.name).includes(q)),
  )

  // ---- tên miền ----
  const addDomain = () => {
    const error = validateDomain(domainText, view.domains)
    if (error) {
      setDomainError(error)
      return
    }
    patch({ domains: [...view.domains, normalizeDomain(domainText)] })
    setDomainText('')
    setDomainError(undefined)
  }

  const save = () => {
    const latest = state.policies[childId] ?? policy
    // Chỉ ghi đè phần màn này sửa; quota và lịch tuần lấy bản mới nhất để không đè thay đổi từ tab khác.
    dispatch({ type: 'savePolicy', childId, policy: { ...latest, ...view } })
    onDiscard()
  }

  const blocking = view.domainMode === 'blocklist'

  return (
    <>
      <Topbar
        title="Ứng dụng và tên miền"
        actions={
          <>
            <Badge tone={status.tone} dot>
              {status.text}
            </Badge>
            {dirty && <Button variant="ghost" onClick={onDiscard}>Hoàn tác</Button>}
            <Button variant="primary" disabled={!dirty || limitErrors.length > 0} onClick={save}>
              Lưu thay đổi
            </Button>
          </>
        }
      />

      <div className="flex flex-wrap items-start gap-4">
        <Card
          title="Ứng dụng"
          className="flex-[1.9_1_560px]"
          action={<span className="text-xs text-faint">Giới hạn/ngày không vượt quota ngày ({formatDuration(dailyQuota)})</span>}
        >
          <div className="mb-3 flex flex-wrap items-center gap-2.5">
            <label className="flex h-11 min-w-[200px] flex-1 items-center gap-2.5 rounded-control border border-axis bg-surface px-3.5 text-faint focus-within:border-primary">
              <Search className="size-[18px] shrink-0" aria-hidden />
              <input
                type="search"
                value={query}
                onChange={(e) => setQuery(e.target.value)}
                placeholder="Tìm ứng dụng"
                aria-label="Tìm ứng dụng"
                className="w-full bg-transparent text-sm text-ink outline-none placeholder:text-faint"
              />
            </label>
            <Segmented
              variant="pills"
              aria-label="Lọc ứng dụng"
              value={filter}
              onChange={setFilter}
              options={[
                { value: 'all', label: 'Tất cả' },
                { value: 'block', label: 'Bị chặn' },
                { value: 'limit', label: 'Giới hạn' },
              ]}
            />
          </div>

          <div role="table" aria-label="Danh sách ứng dụng">
            <div role="row" className="grid grid-cols-[minmax(0,1fr)_92px_226px_110px] items-center gap-2.5 pb-2 text-xs font-semibold text-faint">
              <span role="columnheader">Ứng dụng</span>
              <span role="columnheader">Nhóm</span>
              <span role="columnheader">Quy tắc</span>
              <span role="columnheader">Giới hạn/ngày</span>
            </div>

            {visible.length === 0 && newApps.length === 0 ? (
              <EmptyState icon={Search} title="Không tìm thấy ứng dụng nào">
                Thử đổi từ khóa hoặc chọn “Tất cả”.
              </EmptyState>
            ) : (
              visible.map((app) => {
                const style = groupStyleOf(app.group)
                const sched = scheduleName(app.blockedBy)
                const error = errorOf(app.id)
                return (
                  <div key={app.id} role="row" className="grid grid-cols-[minmax(0,1fr)_92px_226px_110px] items-center gap-2.5 border-t border-line py-2.5">
                    <div role="cell" className="flex min-w-0 items-center gap-2.5">
                      <span className={cn('grid size-9 shrink-0 place-items-center rounded-control', style.tile)}>
                        <style.icon className="size-[18px]" aria-hidden />
                      </span>
                      <div className="min-w-0">
                        <b className="block truncate text-sm font-semibold">{app.name}</b>
                        {sched && <span className="text-xs text-muted">Chặn trong {sched}</span>}
                      </div>
                    </div>
                    <span role="cell">
                      <span className={cn('inline-flex h-[26px] items-center rounded-full px-2.5 text-xs font-semibold', style.tile)}>{app.group}</span>
                    </span>
                    <div role="cell">
                      <RuleButtons app={app} onChange={(r) => setRule(app, r)} />
                    </div>
                    <div role="cell">
                      {app.rule === 'limit' ? (
                        <LimitInput
                          app={app}
                          error={error}
                          onChange={(text) => updateApp(app.id, { limitMinutes: text === '' ? undefined : Number(text) })}
                        />
                      ) : (
                        <span className="block text-center text-muted">—</span>
                      )}
                    </div>
                  </div>
                )
              })
            )}

            {newApps.map((app) => (
              <div
                key={app.id}
                role="row"
                className="mt-1.5 grid grid-cols-[minmax(0,1fr)_92px_226px_110px] items-center gap-2.5 border-t-2 border-dashed border-axis py-3.5"
              >
                <div role="cell" className="flex min-w-0 items-center gap-2.5">
                  <span className="grid size-9 shrink-0 place-items-center rounded-control border-2 border-dashed border-axis bg-surface text-muted">
                    <NewAppIcon className="size-[18px]" aria-hidden />
                  </span>
                  <div className="min-w-0">
                    <b className="block truncate text-sm font-semibold">{app.name}</b>
                    <span className="text-xs text-muted">Chưa phân loại · vẫn tính vào quota</span>
                  </div>
                </div>
                <span role="cell" />
                <div role="cell">
                  <RuleButtons app={app} only={['allow', 'block']} onChange={(r) => setRule(app, r)} />
                </div>
                <span role="cell" />
              </div>
            ))}
          </div>

          <label className="mt-3 flex items-center gap-2.5 text-[13px] text-muted">
            <input
              type="checkbox"
              checked={view.notifyNewApps}
              onChange={(e) => patch({ notifyNewApps: e.target.checked })}
              className="size-[18px] accent-primary"
            />
            Báo cho phụ huynh khi phát hiện ứng dụng mới
          </label>
        </Card>

        <Card title="Tên miền" className="flex flex-[1_1_280px] flex-col gap-3">
          <Segmented
            aria-label="Chế độ tên miền"
            value={view.domainMode}
            onChange={(m) => patch({ domainMode: m })}
            options={[
              { value: 'blocklist', label: 'Chặn danh sách' },
              { value: 'allowlist', label: 'Chỉ cho phép' },
            ]}
          />
          <form
            className="flex items-start gap-2"
            onSubmit={(e) => {
              e.preventDefault()
              addDomain()
            }}
          >
            <div className="flex-1">
              <TextField
                label="Thêm tên miền"
                value={domainText}
                onChange={(e) => {
                  setDomainText(e.target.value)
                  setDomainError(undefined)
                }}
                placeholder="vd: tenmien.example"
                error={domainError}
              />
            </div>
            <Button type="submit" variant="primary" icon={Plus} className="mt-[25px]">
              Thêm
            </Button>
          </form>

          <span className="mt-1 text-[13px] text-muted">
            {blocking ? 'Đang chặn' : 'Đang cho phép'} ({view.domains.length})
          </span>
          {!blocking && (
            <p className="rounded-control bg-warning-soft px-3 py-2 text-xs text-warning">
              Chỉ các tên miền trong danh sách này mở được. Tên miền khác đều bị chặn.
            </p>
          )}
          {view.domains.length === 0 ? (
            <p className="py-3 text-sm text-faint">{blocking ? 'Chưa chặn tên miền nào.' : 'Chưa cho phép tên miền nào.'}</p>
          ) : (
            <ul className="flex flex-col gap-1.5">
              {view.domains.map((d) => (
                <li key={d} className="flex h-[46px] items-center gap-2.5 rounded-control border border-line bg-surface pr-1.5 pl-3 text-sm">
                  <span className="min-w-0 flex-1 truncate">{d}</span>
                  <button
                    type="button"
                    aria-label={`Xóa ${d} khỏi danh sách`}
                    onClick={() => patch({ domains: view.domains.filter((x) => x !== d) })}
                    className="grid size-9 place-items-center rounded-lg text-muted transition-[background-color,color,transform] duration-150 ease-out-strong hover:bg-danger-soft hover:text-danger active:scale-95"
                  >
                    <Trash2 className="size-4" aria-hidden />
                  </button>
                </li>
              ))}
            </ul>
          )}
        </Card>
      </div>
    </>
  )
}

function RuleButtons({ app, onChange, only }: { app: AppEntry; onChange: (rule: Rule) => void; only?: Rule[] }) {
  const rules = only ?? (['allow', 'limit', 'block'] as Rule[])
  return (
    <div role="radiogroup" aria-label={`Quy tắc cho ${app.name}`} className="inline-flex overflow-hidden rounded-control border border-axis bg-surface">
      {rules.map((r) => (
        <button
          key={r}
          type="button"
          role="radio"
          aria-checked={app.rule === r}
          onClick={() => onChange(r)}
          className={cn(
            'h-10 px-3 text-[13px] whitespace-nowrap transition-colors duration-150',
            app.rule === r ? RULE_ACTIVE[r] : 'text-muted hover:bg-primary-soft',
          )}
        >
          {RULE_LABEL[r]}
        </button>
      ))}
    </div>
  )
}

function LimitInput({ app, error, onChange }: { app: AppEntry; error: string | undefined; onChange: (text: string) => void }) {
  const id = `limit-${app.id}`
  return (
    <div>
      <label htmlFor={id} className="sr-only">
        Giới hạn mỗi ngày cho {app.name}, tính bằng phút
      </label>
      <div className={cn('flex h-10 items-center rounded-control border bg-surface pr-2.5', error ? 'border-2 border-danger-solid' : 'border-axis focus-within:border-primary')}>
        <input
          id={id}
          inputMode="numeric"
          value={app.limitMinutes ?? ''}
          aria-invalid={error ? true : undefined}
          onChange={(e) => onChange(digitsOnly(e.target.value))}
          className="w-full bg-transparent px-2.5 text-right text-[13px] font-bold outline-none"
        />
        <span className="text-xs text-muted">phút</span>
      </div>
      {error && <p className="mt-1 text-[11px] leading-tight font-semibold text-danger">{error}</p>}
    </div>
  )
}
