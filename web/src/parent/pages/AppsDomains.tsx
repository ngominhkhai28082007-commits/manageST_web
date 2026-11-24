import { Ban, CircleCheck, LayoutGrid, Plus, RotateCcw, Search, Timer, Trash2, X } from 'lucide-react'
import type { LucideIcon } from 'lucide-react'
import { useState } from 'react'
import { Badge } from '../../components/ui/Badge.tsx'
import { Button } from '../../components/ui/Button.tsx'
import { Card } from '../../components/ui/Card.tsx'
import { EmptyState } from '../../components/ui/EmptyState.tsx'
import { Segmented } from '../../components/ui/Segmented.tsx'
import { TextField } from '../../components/ui/TextField.tsx'
import { CATEGORY_HINT, CATEGORY_LABEL, CATEGORY_ORDER, DEFAULT_CATEGORY_RULES, countByCategory } from '../../data/categories.ts'
import type { AppEntry, CategoryRule, DomainCategory, Policy } from '../../data/types.ts'
import { digitsOnly, normalizeDomain, normalizePathRule, validateAppLimit, validateDomain, validatePathRule } from '../../data/validation.ts'
import { useStore } from '../../data/useStore.ts'
import { groupStyleOf } from '../../lib/appGroup.ts'
import { cn } from '../../lib/cn.ts'
import { dayKeyOf, formatDuration } from '../../lib/time.ts'
import { describePolicyStatus } from '../policyStatus.ts'
import { Topbar } from '../Topbar.tsx'
import { useDraftPolicy } from '../useDraftPolicy.tsx'

/** Phần của chính sách mà màn này sửa. Quota và lịch tuần do màn khác lo. */
type Draft = Pick<Policy, 'apps' | 'notifyNewApps' | 'domainMode' | 'domains' | 'categoryRules' | 'allowDomains' | 'blockedPaths'>

const pick = (p: Policy): Draft => ({
  apps: p.apps,
  notifyNewApps: p.notifyNewApps,
  domainMode: p.domainMode,
  domains: p.domains,
  categoryRules: p.categoryRules,
  allowDomains: p.allowDomains,
  blockedPaths: p.blockedPaths ?? [],
})

const NewAppIcon = groupStyleOf('Chưa phân loại').icon

type Rule = AppEntry['rule']
type Filter = 'all' | 'block' | 'limit'

/** Ba cột của bảng ứng dụng sau cột tên: nhóm, quy tắc, giới hạn/ngày. Dùng chung cho dòng tiêu đề và mọi dòng. */
const ROW_GRID = 'grid min-w-[540px] grid-cols-[minmax(0,1fr)_76px_250px_84px] items-center gap-2'

const RULE_LABEL: Record<Rule, string> = { allow: 'Cho phép', limit: 'Giới hạn', block: 'Chặn' }
const RULE_HINT: Record<Rule, string> = {
  allow: 'Cho phép · dùng thoải mái',
  limit: 'Giới hạn · tối đa số phút đặt cho mỗi ngày',
  block: 'Chặn · không mở được',
}
/**
 * Mỗi quy tắc một icon và một màu nhạt. Ô đang chọn: nền màu nhạt + viền mảnh + icon + chữ đậm.
 * Ô còn lại chỉ có chữ xám, rê chuột thì ám màu của chính nó để biết bấm vào sẽ thành gì.
 */
const RULE_STYLE: Record<Rule, { icon: LucideIcon; on: string; hover: string }> = {
  allow: { icon: CircleCheck, on: 'bg-accent-soft text-accent shadow-[inset_0_0_0_1px_#b9e8d3]', hover: 'hover:bg-accent-soft hover:text-accent' },
  limit: { icon: Timer, on: 'bg-yellow-soft text-yellow-ink shadow-[inset_0_0_0_1px_#f3d77f]', hover: 'hover:bg-yellow-soft hover:text-yellow-ink' },
  block: { icon: Ban, on: 'bg-danger-soft text-danger shadow-[inset_0_0_0_1px_#f5c2c2]', hover: 'hover:bg-danger-soft hover:text-danger' },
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

          <div role="table" aria-label="Danh sách ứng dụng" className="relative max-lg:overflow-x-auto">
            <div role="row" className={cn(ROW_GRID, 'pb-2 text-xs font-semibold text-faint')}>
              <span role="columnheader">Ứng dụng</span>
              <span role="columnheader">Nhóm</span>
              <span role="columnheader">Quy tắc</span>
              <span role="columnheader" className="text-center whitespace-nowrap">
                Giới hạn/ngày
              </span>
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
                  <div key={app.id} role="row" className={cn(ROW_GRID, 'border-t border-line py-2.5')}>
                    <div role="cell" className="flex min-w-0 items-center gap-2">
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
                        <span className="block text-center text-axis" title="Không đặt giới hạn riêng">
                          —
                        </span>
                      )}
                    </div>
                  </div>
                )
              })
            )}

            {newApps.map((app) => (
              <div key={app.id} role="row" className={cn(ROW_GRID, 'mt-1.5 border-t-2 border-dashed border-axis py-3.5')}>
                <div role="cell" className="flex min-w-0 items-center gap-2">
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

      <CategoryCard
        view={view}
        table={state.domainCategories}
        blocking={blocking}
        onChange={(next) => patch(next)}
      />

      <PathRulesCard rules={view.blockedPaths ?? []} onChange={(blockedPaths) => patch({ blockedPaths })} />
    </>
  )
}

/**
 * Chặn theo đường dẫn (đề F2, điểm cộng) ở proxy HTTP cục bộ của agent. Nói thật giới hạn: trang https:// được mã hóa nên chỉ chặn được theo
 * tên miền; Giờ Xanh không giải mã HTTPS (không đọc trộm nội dung trang của con).
 */
function PathRulesCard({ rules, onChange }: { rules: string[]; onChange: (rules: string[]) => void }) {
  const [text, setText] = useState('')
  const [error, setError] = useState<string | undefined>()
  const add = () => {
    const problem = validatePathRule(text, rules)
    if (problem) {
      setError(problem)
      return
    }
    onChange([...rules, normalizePathRule(text)])
    setText('')
  }
  return (
    <Card title="Đường dẫn bị chặn" className="flex flex-col gap-3">
      <p className="text-sm text-muted">
        Chặn một phần của trang thay vì cả trang, ví dụ <b className="text-ink">youtube.com/shorts</b>. Áp dụng khi máy của con dùng proxy của Giờ Xanh,
        và chỉ với trang <b className="text-ink">http://</b>: trang https:// được mã hóa nên chỉ chặn được cả tên miền. Giờ Xanh không giải mã HTTPS
        và không ghi đường dẫn nào con mở.
      </p>
      <form
        className="flex items-start gap-2"
        onSubmit={(e) => {
          e.preventDefault()
          add()
        }}
      >
        <div className="min-w-0 flex-1">
          <TextField
            label="Thêm đường dẫn"
            value={text}
            onChange={(e) => {
              setText(e.target.value)
              setError(undefined)
            }}
            placeholder="vd: tenmien.example/muc-can-chan"
            error={error}
          />
        </div>
        <Button type="submit" variant="primary" icon={Plus} className="mt-[25px]">
          Thêm
        </Button>
      </form>
      {rules.length === 0 ? (
        <p className="py-1 text-sm text-faint">Chưa chặn đường dẫn nào.</p>
      ) : (
        <ul className="flex flex-col gap-1.5">
          {rules.map((r) => (
            <li key={r} className="flex h-[46px] items-center gap-2.5 rounded-control border border-line bg-surface pr-1.5 pl-3 text-sm">
              <span className="min-w-0 flex-1 truncate">{r}</span>
              <button
                type="button"
                aria-label={`Xóa ${r} khỏi danh sách`}
                onClick={() => onChange(rules.filter((x) => x !== r))}
                className="grid size-9 place-items-center rounded-lg text-muted transition-[background-color,color,transform] duration-150 ease-out-strong hover:bg-danger-soft hover:text-danger active:scale-95"
              >
                <Trash2 className="size-4" aria-hidden />
              </button>
            </li>
          ))}
        </ul>
      )}
    </Card>
  )
}

/** Thẻ 6 nhóm tên miền (đề F2.4): mỗi nhóm cho phép hay chặn, kèm danh sách ngoại lệ "luôn cho phép". */
function CategoryCard({
  view,
  table,
  blocking,
  onChange,
}: {
  view: Draft
  table: Record<string, DomainCategory>
  blocking: boolean
  onChange: (next: Pick<Draft, 'categoryRules' | 'allowDomains'>) => void
}) {
  const [text, setText] = useState('')
  const [error, setError] = useState<string | undefined>()
  const counts = countByCategory(table)
  const isDefault = CATEGORY_ORDER.every((c) => view.categoryRules[c] === DEFAULT_CATEGORY_RULES[c])
  const setRule = (category: DomainCategory, rule: CategoryRule) =>
    onChange({ categoryRules: { ...view.categoryRules, [category]: rule }, allowDomains: view.allowDomains })
  const setExceptions = (allowDomains: string[]) => onChange({ categoryRules: view.categoryRules, allowDomains })

  const addException = () => {
    const problem = validateDomain(text, view.allowDomains)
    if (problem) {
      setError(problem)
      return
    }
    setExceptions([...view.allowDomains, normalizeDomain(text)])
    setText('')
    setError(undefined)
  }

  return (
    <Card
      title="Nhóm tên miền"
      className="mt-4"
      action={
        <Button
          variant="ghost"
          icon={RotateCcw}
          disabled={isDefault}
          onClick={() => onChange({ categoryRules: { ...DEFAULT_CATEGORY_RULES }, allowDomains: view.allowDomains })}
        >
          Mặc định 6–11 tuổi
        </Button>
      }
    >
      <p className="mb-3 text-[13px] text-muted">
        Mỗi trang thuộc một nhóm theo bảng phân loại {Object.keys(table).length} trang. Trang con theo nhóm của trang mẹ.
      </p>
      {!blocking && (
        <p className="mb-3 rounded-control bg-warning-soft px-3 py-2 text-xs text-warning">
          Đang ở chế độ “Chỉ cho phép”: nhóm không áp dụng, chỉ các tên miền trong danh sách mở được.
        </p>
      )}

      <ul className={cn('grid gap-2.5 sm:grid-cols-2 xl:grid-cols-3', !blocking && 'opacity-60')} aria-label="Quy tắc theo nhóm">
        {CATEGORY_ORDER.map((category) => {
          const rule = view.categoryRules[category]
          const members = Object.keys(table)
            .filter((d) => table[d] === category)
            .sort()
          return (
            <li key={category} className="flex flex-col gap-2 rounded-control border border-line bg-surface px-3.5 py-3">
              <div className="flex items-start justify-between gap-2">
                <div className="min-w-0">
                  <b className="block text-sm font-semibold">{CATEGORY_LABEL[category]}</b>
                  <span className="text-xs text-muted">{CATEGORY_HINT[category]}</span>
                </div>
                <span className="shrink-0 rounded-full bg-gray-soft px-2 py-0.5 text-xs font-semibold text-muted tabular-nums">
                  {counts[category]} trang
                </span>
              </div>
              <CategoryRuleButtons label={CATEGORY_LABEL[category]} value={rule} onChange={(r) => setRule(category, r)} />
              {category === 'chua_phan_loai' && rule === 'block' && (
                <p className="text-xs font-semibold text-danger">Chặn cả mọi trang không có trong bảng.</p>
              )}
              {members.length > 0 && (
                <details className="text-xs text-muted">
                  <summary className="cursor-pointer select-none hover:text-ink">Xem các trang</summary>
                  <p className="mt-1.5 max-h-32 overflow-y-auto leading-relaxed break-words">{members.join(', ')}</p>
                </details>
              )}
            </li>
          )
        })}
      </ul>

      <div className="mt-4 flex flex-col gap-2 border-t border-line pt-4">
        <b className="text-sm font-semibold">Luôn cho phép ({view.allowDomains.length})</b>
        <span className="text-xs text-muted">Mở được dù nhóm của trang bị chặn. Trang bạn duyệt cho trẻ mở cũng được thêm vào đây.</span>
        <form
          className="flex max-w-[480px] items-start gap-2"
          onSubmit={(e) => {
            e.preventDefault()
            addException()
          }}
        >
          <div className="flex-1">
            <TextField
              label="Thêm ngoại lệ"
              value={text}
              onChange={(e) => {
                setText(e.target.value)
                setError(undefined)
              }}
              placeholder="vd: zalo.me"
              error={error}
            />
          </div>
          <Button type="submit" variant="secondary" icon={Plus} className="mt-[25px]">
            Thêm
          </Button>
        </form>
        {view.allowDomains.length > 0 && (
          <ul className="flex flex-wrap gap-1.5">
            {view.allowDomains.map((d) => (
              <li key={d} className="flex h-9 items-center gap-1 rounded-full border border-line bg-surface pr-1 pl-3 text-sm">
                <span className="max-w-[240px] truncate">{d}</span>
                <button
                  type="button"
                  aria-label={`Bỏ ${d} khỏi ngoại lệ`}
                  onClick={() => setExceptions(view.allowDomains.filter((x) => x !== d))}
                  className="grid size-7 place-items-center rounded-full text-muted transition-[background-color,color,transform] duration-150 ease-out-strong hover:bg-danger-soft hover:text-danger active:scale-95"
                >
                  <X className="size-3.5" aria-hidden />
                </button>
              </li>
            ))}
          </ul>
        )}
      </div>
    </Card>
  )
}

function CategoryRuleButtons({ label, value, onChange }: { label: string; value: CategoryRule; onChange: (rule: CategoryRule) => void }) {
  return (
    <div role="radiogroup" aria-label={`Quy tắc cho nhóm ${label}`} className="grid grid-cols-2 gap-0.5 rounded-full bg-gray-soft p-[3px]">
      {(['allow', 'block'] as const).map((r) => {
        const { icon: Icon, on, hover } = RULE_STYLE[r]
        const checked = value === r
        return (
          <button
            key={r}
            type="button"
            role="radio"
            aria-checked={checked}
            onClick={() => onChange(r)}
            className={cn(
              'inline-flex h-[34px] items-center justify-center gap-1 rounded-full text-[12.5px] whitespace-nowrap transition-[background-color,color,transform] duration-150 ease-out-strong active:scale-[0.97]',
              checked ? cn(on, 'font-semibold') : cn('font-medium text-muted', hover),
            )}
          >
            {checked && <Icon className="size-3.5 shrink-0" aria-hidden />}
            {RULE_LABEL[r]}
          </button>
        )
      })}
    </div>
  )
}

function RuleButtons({ app, onChange, only }: { app: AppEntry; onChange: (rule: Rule) => void; only?: Rule[] }) {
  const rules = only ?? (['allow', 'limit', 'block'] as Rule[])
  return (
    // Thanh "viên thuốc": các ô chia đều bề rộng (hàng chỉ có 2 lựa chọn vẫn dài bằng 3 ô), nên đổi quy tắc không làm thanh đổi cỡ.
    <div
      role="radiogroup"
      aria-label={`Quy tắc cho ${app.name}`}
      className="grid w-[250px] auto-cols-fr grid-flow-col gap-0.5 rounded-full bg-gray-soft p-[3px]"
    >
      {rules.map((r) => {
        const { icon: Icon, on, hover } = RULE_STYLE[r]
        const checked = app.rule === r
        return (
          <button
            key={r}
            type="button"
            role="radio"
            aria-checked={checked}
            title={RULE_HINT[r]}
            onClick={() => onChange(r)}
            className={cn(
              'inline-flex h-[34px] min-w-0 items-center justify-center gap-[3px] rounded-full px-0.5 text-[12.5px] whitespace-nowrap transition-[background-color,color,transform] duration-150 ease-out-strong active:scale-[0.97]',
              checked ? cn(on, 'font-semibold') : cn('font-medium text-muted', hover),
            )}
          >
            {checked && <Icon className="size-3.5 shrink-0" aria-hidden />}
            {RULE_LABEL[r]}
          </button>
        )
      })}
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
      <div
        className={cn(
          'flex h-10 items-center gap-1 rounded-full px-2.5',
          error
            ? 'bg-surface shadow-[inset_0_0_0_2px_var(--color-danger-solid)]'
            : 'bg-yellow-soft text-yellow-ink shadow-[inset_0_0_0_1px_#f3d77f] focus-within:shadow-[inset_0_0_0_2px_var(--color-primary)]',
        )}
      >
        <Timer className="size-3 shrink-0" aria-hidden />
        <input
          id={id}
          inputMode="numeric"
          value={app.limitMinutes ?? ''}
          aria-invalid={error ? true : undefined}
          onChange={(e) => onChange(digitsOnly(e.target.value))}
          className="w-full min-w-0 bg-transparent text-right text-[13px] font-bold outline-none"
        />
        <span className="text-xs">phút</span>
      </div>
      {error && <p className="mt-1 text-[11px] leading-tight font-semibold text-danger">{error}</p>}
    </div>
  )
}
