import { ListChecks } from 'lucide-react'
import { useState } from 'react'
import type { FormEvent } from 'react'
import { Badge } from '../../components/ui/Badge.tsx'
import { Button } from '../../components/ui/Button.tsx'
import { Card } from '../../components/ui/Card.tsx'
import { TextField } from '../../components/ui/TextField.tsx'
import { missionsOf, primaryDevice } from '../../data/selectors.ts'
import type { Mission } from '../../data/types.ts'
import { useStore } from '../../data/useStore.ts'
import { MISSION_TITLE_MAX, validateMission } from '../../data/validation.ts'
import { formatWhen } from '../../lib/time.ts'

const MINUTE_OPTIONS = [10, 15, 20, 30, 45, 60]

/** "Vừa xong" giữa câu thành "vừa xong". */
const lowerFirst = (s: string) => s.charAt(0).toLowerCase() + s.slice(1)

const STATUS: Record<Mission['status'], { label: string; tone: 'warning' | 'primary' | 'accent' | 'neutral' }> = {
  done: { label: 'Đã báo xong, chờ bạn duyệt', tone: 'warning' },
  open: { label: 'Đang chờ con làm', tone: 'primary' },
  approved: { label: 'Đã thưởng', tone: 'accent' },
  cancelled: { label: 'Đã hủy', tone: 'neutral' },
}

/**
 * Nhiệm vụ có thưởng giờ (đề F1, điểm cộng). Phụ huynh giao việc kèm số phút thưởng; trẻ báo "Xong rồi" trên máy; phụ huynh duyệt thì
 * máy trẻ được cộng giờ (lệnh grant-time như duyệt yêu cầu xin giờ), hoặc trả lại để con làm nốt. Mọi bước đều có trong nhật ký trẻ đọc được.
 */
export function MissionsCard() {
  const { state, dispatch } = useStore()
  const child = state.children.find((c) => c.id === state.selectedChildId) ?? state.children[0]
  const [title, setTitle] = useState('')
  const [minutes, setMinutes] = useState(15)
  const [error, setError] = useState<string | undefined>()

  if (!child) return null
  const missions = missionsOf(state, child.id)
  const waiting = missions.filter((m) => m.status === 'done').length
  const canGrant = primaryDevice(state, child.id) !== undefined

  const assign = (e: FormEvent) => {
    e.preventDefault()
    const problem = validateMission(title, minutes)
    setError(problem ?? undefined)
    if (problem) return
    dispatch({ type: 'assignMission', childId: child.id, title, minutes })
    setTitle('')
  }

  return (
    <Card
      title={`Nhiệm vụ của ${child.name}`}
      action={waiting > 0 ? <Badge tone="warning">{waiting} chờ duyệt</Badge> : undefined}
    >
      <p className="text-sm text-muted">Giao việc nhỏ kèm phút thưởng. Con báo xong trên máy, bạn duyệt thì máy của con được cộng giờ.</p>

      <form onSubmit={assign} noValidate className="mt-4 flex flex-wrap items-end gap-3">
        <div className="min-w-0 flex-[1_1_260px]">
          <TextField
            label="Việc cần làm"
            value={title}
            maxLength={MISSION_TITLE_MAX}
            placeholder="Ví dụ: Dọn góc học tập"
            onChange={(e) => {
              setTitle(e.target.value)
              setError(undefined)
            }}
            error={error}
          />
        </div>
        <label className="flex flex-col gap-1.5 text-[13px] font-semibold">
          Thưởng
          <select
            value={minutes}
            onChange={(e) => setMinutes(Number(e.target.value))}
            className="h-11 rounded-control border border-axis bg-surface px-3 text-sm font-semibold"
          >
            {MINUTE_OPTIONS.map((m) => (
              <option key={m} value={m}>
                +{m} phút
              </option>
            ))}
          </select>
        </label>
        <Button type="submit" variant="primary" icon={ListChecks} className="h-11">
          Giao nhiệm vụ
        </Button>
      </form>

      {missions.length === 0 ? (
        <p className="mt-4 border-t border-line pt-4 text-sm text-muted">Chưa có nhiệm vụ nào.</p>
      ) : (
        <ul className="mt-4 flex flex-col">
          {missions.map((m) => (
            <li key={m.id} className="flex flex-wrap items-center gap-x-4 gap-y-2 border-t border-line py-3">
              <div className="min-w-0 flex-[1_1_220px]">
                <p className="font-semibold break-words">{m.title}</p>
                <p className="mt-0.5 text-xs text-muted">
                  +{m.minutes} phút · giao {lowerFirst(formatWhen(m.createdAt, state.now))}
                  {m.doneAt ? ` · báo xong ${lowerFirst(formatWhen(m.doneAt, state.now))}` : ''}
                </p>
              </div>
              <Badge tone={STATUS[m.status].tone}>{STATUS[m.status].label}</Badge>
              {m.status === 'done' && (
                <div className="flex gap-2">
                  <Button size="sm" variant="primary" disabled={!canGrant} onClick={() => dispatch({ type: 'approveMission', missionId: m.id })}>
                    Duyệt +{m.minutes} phút
                  </Button>
                  <Button size="sm" onClick={() => dispatch({ type: 'returnMission', missionId: m.id })}>
                    Trả lại
                  </Button>
                </div>
              )}
              {m.status === 'open' && (
                <Button size="sm" variant="ghost" onClick={() => dispatch({ type: 'cancelMission', missionId: m.id })}>
                  Hủy
                </Button>
              )}
            </li>
          ))}
        </ul>
      )}
      {!canGrant && waiting > 0 && (
        <p className="mt-2 text-[13px] text-muted">{child.name} chưa có máy nào đang được quản lý, nên chưa cộng giờ được.</p>
      )}
    </Card>
  )
}
