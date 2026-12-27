import { addMinutes, DAY_KEYS, dateOf, formatDuration, isValidIso } from '../lib/time.ts'
import type { Action } from './actions.ts'
import { openSite } from './categories.ts'
import { createDefaultPolicy, createSeed } from './seed.ts'
import { isDeviceActive, PAUSE_MINUTES, primaryDevice, remainingToday } from './selectors.ts'
import type { AppState, AuditEntry, ChildRequest, Command, CommandKind, Device, Mission, UsageDay } from './types.ts'
import {
  digitsOnly,
  findAccount,
  MAX_GRANT,
  MIN_BIRTH_YEAR,
  MIN_GRANT,
  normalizePairingCode,
  PAIRING_ALPHABET,
  PAIRING_LENGTH,
  validatePassword,
  validatePhone,
  validateMission,
  validateUsername,
} from './validation.ts'

/** Tạo id mới cho một danh sách: "req" + các id "req-1", "req-2" đã có -> "req-3". Hàm thuần nên test được. */
export type IdFactory = (prefix: string, existing: readonly { id: string }[]) => string

export const nextId: IdFactory = (prefix, existing) => {
  const pattern = new RegExp(`^${prefix}-(\\d+)$`)
  let max = 0
  for (const { id } of existing) {
    const m = pattern.exec(id)
    if (m) max = Math.max(max, Number(m[1]))
  }
  return `${prefix}-${max + 1}`
}

const isMinutes = (n: unknown): n is number =>
  typeof n === 'number' && Number.isInteger(n) && n >= MIN_GRANT && n <= MAX_GRANT

/** Mã ghép nối 8 ký tự (giống máy chủ), sinh từ một chuỗi hạt giống nên kết quả lặp lại được khi test. */
function makeCode(seed: string): string {
  let h = 2166136261
  let code = ''
  for (let i = 0; i < PAIRING_LENGTH; i++) {
    for (const ch of `${seed}|${i}`) {
      h ^= ch.charCodeAt(0)
      h = Math.imul(h, 16777619)
    }
    code += PAIRING_ALPHABET[(h >>> 0) % PAIRING_ALPHABET.length]
  }
  return code
}

const KIND_LABEL: Record<CommandKind, string> = {
  'grant-time': 'cộng giờ',
  'open-app': 'mở ứng dụng',
  'open-site': 'mở trang web',
  'delete-data': 'xóa dữ liệu',
  policy: 'gửi chính sách',
  revoke: 'thu hồi',
  'lock-now': 'khóa máy',
  unlock: 'mở khóa',
  pause: 'tạm nghỉ',
  resume: 'kết thúc tạm nghỉ',
}

const missionDetail = (m: Mission): string => `${m.title} · +${m.minutes} phút`

export function reducer(s: AppState, a: Action, ids: IdFactory = nextId): AppState {
  // ---- các hàm nhỏ dùng chung ----
  const withAudit = (state: AppState, entry: Omit<AuditEntry, 'id' | 'at'>): AppState => ({
    ...state,
    audit: [...state.audit, { id: ids('aud', state.audit), at: state.now, ...entry }],
  })
  const device = (id: string): Device | undefined => s.devices.find((d) => d.id === id)
  const childName = (id: string): string => s.children.find((c) => c.id === id)?.name ?? 'trẻ'
  const appName = (childId: string, appId: string | undefined): string =>
    s.policies[childId]?.apps.find((x) => x.id === appId)?.name ?? 'ứng dụng'
  const patchRequest = (id: string, patch: Partial<ChildRequest>): ChildRequest[] =>
    s.requests.map((r) => (r.id === id ? { ...r, ...patch } : r))
  const patchDevice = (id: string, patch: Partial<Device>): Device[] =>
    s.devices.map((d) => (d.id === id ? { ...d, ...patch } : d))
  const newCommand = (patch: Omit<Command, 'id' | 'state' | 'createdAt'>): Command => ({
    id: ids('cmd', s.commands),
    state: 'sent',
    createdAt: s.now,
    ...patch,
  })
  /** Lệnh dành cho cả trẻ tới mọi máy đang hoạt động, giống máy chủ (`send_to_child`). Cộng giờ mang chung `grantId`. */
  const toChild = (commands: readonly Command[], childId: string, patch: Omit<Command, 'id' | 'state' | 'createdAt' | 'deviceId'>): Command[] => {
    const out = [...commands]
    const grantId = patch.kind === 'grant-time' ? ids('cmd', out) : undefined
    for (const dev of s.devices.filter((d) => d.childId === childId && isDeviceActive(d))) {
      out.push({ id: ids('cmd', out), state: 'sent', createdAt: s.now, deviceId: dev.id, ...patch, ...(grantId ? { grantId } : {}) })
    }
    return out
  }

  switch (a.type) {
    // ===== Chung =====
    case 'reset':
      return createSeed()

    case 'selectChild':
      if (a.childId === s.selectedChildId || !s.children.some((c) => c.id === a.childId)) return s
      return { ...s, selectedChildId: a.childId }

    // ===== Yêu cầu của trẻ =====
    case 'sendTimeRequest': {
      const dev = device(a.deviceId)
      if (!dev || !isDeviceActive(dev) || !isMinutes(a.minutes)) return s
      // Đã có yêu cầu xin giờ đang chờ thì chưa gửi thêm được (trẻ có nút "Hủy yêu cầu").
      if (s.requests.some((r) => r.deviceId === dev.id && r.kind === 'time' && r.status === 'pending')) return s
      const request: ChildRequest = {
        id: ids('req', s.requests),
        childId: dev.childId,
        deviceId: dev.id,
        kind: 'time',
        createdAt: s.now,
        minutes: a.minutes,
        reason: a.reason,
        ...(a.note ? { note: a.note } : {}),
        status: 'pending',
      }
      return withAudit(
        { ...s, requests: [...s.requests, request] },
        { actor: 'child', childId: dev.childId, action: 'Gửi yêu cầu xin thêm giờ', detail: `+${a.minutes} phút · ${a.reason}` },
      )
    }

    case 'sendAppRequest': {
      const dev = device(a.deviceId)
      if (!dev || !isDeviceActive(dev) || !isMinutes(a.minutes)) return s
      if (!s.policies[dev.childId]?.apps.some((x) => x.id === a.appId)) return s
      if (s.requests.some((r) => r.deviceId === dev.id && r.kind === 'app' && r.appId === a.appId && r.status === 'pending')) return s
      const request: ChildRequest = {
        id: ids('req', s.requests),
        childId: dev.childId,
        deviceId: dev.id,
        kind: 'app',
        createdAt: s.now,
        appId: a.appId,
        minutes: a.minutes,
        reason: a.reason,
        status: 'pending',
      }
      return withAudit(
        { ...s, requests: [...s.requests, request] },
        {
          actor: 'child',
          childId: dev.childId,
          action: 'Gửi yêu cầu xin mở ứng dụng',
          detail: `${appName(dev.childId, a.appId)} · ${a.minutes} phút · ${a.reason}`,
        },
      )
    }

    case 'sendSiteRequest': {
      const dev = device(a.deviceId)
      const domain = a.domain.trim().toLowerCase()
      if (!dev || !isDeviceActive(dev) || !domain) return s
      if (s.requests.some((r) => r.deviceId === dev.id && r.kind === 'site' && r.domain === domain && r.status === 'pending')) return s
      const request: ChildRequest = {
        id: ids('req', s.requests),
        childId: dev.childId,
        deviceId: dev.id,
        kind: 'site',
        createdAt: s.now,
        domain,
        status: 'pending',
      }
      return withAudit(
        { ...s, requests: [...s.requests, request] },
        { actor: 'child', childId: dev.childId, action: 'Gửi yêu cầu xin mở trang web', detail: domain },
      )
    }

    case 'cancelRequest': {
      const req = s.requests.find((r) => r.id === a.requestId)
      if (!req || req.status !== 'pending') return s
      return withAudit(
        { ...s, requests: patchRequest(req.id, { status: 'cancelled', decidedAt: s.now }) },
        { actor: 'child', childId: req.childId, action: 'Hủy yêu cầu', detail: describeRequest(req, appName(req.childId, req.appId)) },
      )
    }

    case 'sendRevokeRequest': {
      const dev = device(a.deviceId)
      if (!dev || !isDeviceActive(dev)) return s
      if (s.requests.some((r) => r.deviceId === dev.id && r.kind === 'revoke' && r.status === 'pending')) return s
      const request: ChildRequest = {
        id: ids('req', s.requests),
        childId: dev.childId,
        deviceId: dev.id,
        kind: 'revoke',
        createdAt: s.now,
        ...(a.note ? { note: a.note } : {}),
        status: 'pending',
      }
      return withAudit(
        { ...s, requests: [...s.requests, request] },
        { actor: 'child', childId: dev.childId, action: 'Gửi yêu cầu thu hồi đồng thuận', detail: dev.name },
      )
    }

    // ===== Quyết định của phụ huynh =====
    case 'approveRequest': {
      const req = s.requests.find((r) => r.id === a.requestId)
      if (!req || req.status !== 'pending' || req.kind === 'revoke') return s
      if (req.kind !== 'site' && !isMinutes(a.minutes)) return s
      const dev = device(req.deviceId)
      if (!dev || !isDeviceActive(dev)) return s

      const kind: CommandKind = req.kind === 'time' ? 'grant-time' : req.kind === 'app' ? 'open-app' : 'open-site'
      const command = newCommand({
        deviceId: dev.id,
        kind,
        requestId: req.id,
        ...(req.kind !== 'site' ? { minutes: a.minutes } : {}),
        ...(req.appId ? { appId: req.appId } : {}),
        ...(req.domain ? { domain: req.domain } : {}),
      })
      const message = a.message?.trim()
      const detail =
        req.kind === 'time'
          ? `+${a.minutes} phút cho ${childName(req.childId)}`
          : req.kind === 'app'
            ? `Mở ${appName(req.childId, req.appId)} ${a.minutes} phút`
            : `Mở ${req.domain}`
      return withAudit(
        {
          ...s,
          commands: [...s.commands, command],
          requests: patchRequest(req.id, {
            status: 'approved',
            decidedAt: s.now,
            commandId: command.id,
            ...(req.kind === 'time' ? { grantedMinutes: a.minutes } : {}),
            ...(message ? { parentMessage: message } : {}),
          }),
        },
        { actor: 'parent', childId: req.childId, action: 'Duyệt yêu cầu', detail },
      )
    }

    case 'rejectRequest': {
      const req = s.requests.find((r) => r.id === a.requestId)
      if (!req || req.status !== 'pending' || req.kind === 'revoke') return s
      const message = a.message?.trim()
      return withAudit(
        { ...s, requests: patchRequest(req.id, { status: 'rejected', decidedAt: s.now, ...(message ? { parentMessage: message } : {}) }) },
        { actor: 'parent', childId: req.childId, action: 'Từ chối yêu cầu', detail: describeRequest(req, appName(req.childId, req.appId)) },
      )
    }

    // Thu hồi đồng thuận: phụ huynh chỉ có nút xác nhận, không có đường từ chối (Quy định 4).
    case 'confirmRevoke': {
      const req = s.requests.find((r) => r.id === a.requestId)
      if (!req || req.status !== 'pending' || req.kind !== 'revoke') return s
      const dev = device(req.deviceId)
      if (!dev) return s
      const command = newCommand({ deviceId: dev.id, kind: 'revoke', requestId: req.id })
      return withAudit(
        {
          ...s,
          devices: patchDevice(dev.id, { status: 'revoked' }),
          // App ngừng ghi ngay nên lệnh này coi như đã áp dụng.
          commands: [
            ...s.commands.map((c): Command =>
              c.deviceId === dev.id && (c.state === 'sent' || c.state === 'received') ? { ...c, state: 'cancelled' } : c,
            ),
            { ...command, state: 'applied', appliedAt: s.now },
          ],
          requests: s.requests.map((r) =>
            r.id === req.id
              ? { ...r, status: 'confirmed', decidedAt: s.now, commandId: command.id }
              : r.deviceId === dev.id && r.status === 'pending'
                ? { ...r, status: 'cancelled', decidedAt: s.now }
                : r,
          ),
        },
        { actor: 'parent', childId: req.childId, action: 'Xác nhận thu hồi', detail: dev.name },
      )
    }

    // Phụ huynh tự thu hồi đồng thuận: giống xác nhận yêu cầu của trẻ, máy ngừng ghi ngay.
    case 'lockDevice':
    case 'unlockDevice': {
      const dev = device(a.deviceId)
      if (!dev || !isDeviceActive(dev)) return s
      const lock = a.type === 'lockDevice'
      return withAudit(
        { ...s, commands: [...s.commands, newCommand({ deviceId: dev.id, kind: lock ? 'lock-now' : 'unlock' })] },
        { actor: 'parent', childId: dev.childId, action: lock ? 'Khóa máy ngay' : 'Mở khóa máy', detail: dev.name },
      )
    }

    // ===== Nhiệm vụ có thưởng giờ =====
    case 'assignMission': {
      if (validateMission(a.title, a.minutes) || !s.children.some((c) => c.id === a.childId)) return s
      const missions = s.missions ?? []
      const mission: Mission = { id: ids('mis', missions), childId: a.childId, title: a.title.trim(), minutes: a.minutes, status: 'open', createdAt: s.now }
      return withAudit(
        { ...s, missions: [...missions, mission] },
        { actor: 'parent', childId: a.childId, action: 'Giao nhiệm vụ', detail: missionDetail(mission) },
      )
    }

    case 'missionDone':
    case 'approveMission':
    case 'returnMission':
    case 'cancelMission': {
      const mission = (s.missions ?? []).find((m) => m.id === a.missionId)
      if (!mission) return s
      const patch = (p: Partial<Mission>): Mission[] => (s.missions ?? []).map((m) => (m.id === mission.id ? { ...m, ...p } : m))
      const log = (actor: 'parent' | 'child', action: string) => ({ actor, childId: mission.childId, action, detail: missionDetail(mission) })
      if (a.type === 'missionDone') {
        if (mission.status !== 'open') return s
        return withAudit({ ...s, missions: patch({ status: 'done', doneAt: s.now }) }, log('child', 'Báo xong nhiệm vụ'))
      }
      if (a.type === 'returnMission') {
        if (mission.status !== 'done') return s
        return withAudit({ ...s, missions: patch({ status: 'open', doneAt: undefined }) }, log('parent', 'Trả lại nhiệm vụ'))
      }
      if (a.type === 'cancelMission') {
        if (mission.status !== 'open' && mission.status !== 'done') return s
        return withAudit({ ...s, missions: patch({ status: 'cancelled', decidedAt: s.now }) }, log('parent', 'Hủy nhiệm vụ'))
      }
      // Duyệt: cộng giờ bằng lệnh grant-time như duyệt yêu cầu xin giờ.
      if (mission.status !== 'done' || !primaryDevice(s, mission.childId)) return s
      return withAudit(
        {
          ...s,
          missions: patch({ status: 'approved', decidedAt: s.now }),
          commands: toChild(s.commands, mission.childId, { kind: 'grant-time', minutes: mission.minutes }),
        },
        log('parent', 'Duyệt nhiệm vụ'),
      )
    }

    case 'pauseDevice':
    case 'resumeDevice': {
      const dev = device(a.deviceId)
      if (!dev || !isDeviceActive(dev)) return s
      const pause = a.type === 'pauseDevice'
      const command = pause ? newCommand({ deviceId: dev.id, kind: 'pause', minutes: PAUSE_MINUTES }) : newCommand({ deviceId: dev.id, kind: 'resume' })
      return withAudit(
        { ...s, commands: [...s.commands, command] },
        { actor: 'parent', childId: dev.childId, action: pause ? 'Tạm nghỉ kiểm soát 2 giờ' : 'Kết thúc tạm nghỉ', detail: dev.name },
      )
    }

    case 'revokeDevice': {
      const dev = device(a.deviceId)
      if (!dev || !isDeviceActive(dev)) return s
      const command = newCommand({ deviceId: dev.id, kind: 'revoke' })
      return withAudit(
        {
          ...s,
          devices: patchDevice(dev.id, { status: 'revoked', lastSeen: s.now }),
          commands: [
            ...s.commands.map((c): Command =>
              c.deviceId === dev.id && (c.state === 'sent' || c.state === 'received') ? { ...c, state: 'cancelled' } : c,
            ),
            { ...command, state: 'applied', appliedAt: s.now },
          ],
          requests: s.requests.map((r) =>
            r.deviceId === dev.id && r.status === 'pending' ? { ...r, status: 'cancelled', decidedAt: s.now } : r,
          ),
        },
        { actor: 'parent', childId: dev.childId, action: 'Thu hồi đồng thuận', detail: dev.name },
      )
    }

    // Gỡ hẳn một thiết bị khỏi tài khoản: máy ngừng ghi và biến mất khỏi danh sách. Dữ liệu đã ghi vẫn thuộc về trẻ cho tới khi xóa.
    case 'unlinkDevice': {
      const dev = device(a.deviceId)
      if (!dev) return s
      return withAudit(
        {
          ...s,
          devices: s.devices.filter((d) => d.id !== dev.id),
          requests: s.requests.map((r) =>
            r.deviceId === dev.id && r.status === 'pending' ? { ...r, status: 'cancelled', decidedAt: s.now } : r,
          ),
          commands: s.commands.map((c) =>
            c.deviceId === dev.id && (c.state === 'sent' || c.state === 'received') ? { ...c, state: 'cancelled' } : c,
          ),
          pairing: s.pairing?.deviceId === dev.id ? undefined : s.pairing,
        },
        { actor: 'parent', childId: dev.childId, action: 'Gỡ thiết bị', detail: dev.name },
      )
    }

    // ===== Máy của trẻ =====
    case 'uninstallApp':
    case 'uninstallByParent': {
      const dev = device(a.deviceId)
      if (!dev || !isDeviceActive(dev)) return s
      return withAudit(
        {
          ...s,
          devices: patchDevice(dev.id, { status: 'uninstalled', lastSeen: s.now }),
          requests: s.requests.map((r) =>
            r.deviceId === dev.id && r.status === 'pending' ? { ...r, status: 'cancelled', decidedAt: s.now } : r,
          ),
          commands: s.commands.map((c) =>
            c.deviceId === dev.id && (c.state === 'sent' || c.state === 'received') ? { ...c, state: 'cancelled' } : c,
          ),
        },
        a.type === 'uninstallApp'
          ? { actor: 'child', childId: dev.childId, action: 'Gỡ app', detail: dev.name }
          : { actor: 'parent', childId: dev.childId, action: 'Gỡ app bằng mật khẩu phụ huynh', detail: dev.name },
      )
    }

    // ===== Chính sách =====
    case 'addBonusTime': {
      if (!primaryDevice(s, a.childId) || !isMinutes(a.minutes)) return s
      return withAudit(
        { ...s, commands: toChild(s.commands, a.childId, { kind: 'grant-time', minutes: a.minutes }) },
        { actor: 'parent', childId: a.childId, action: 'Cộng giờ', detail: `+${a.minutes} phút cho ${childName(a.childId)}` },
      )
    }

    case 'savePolicy': {
      const old = s.policies[a.childId]
      if (!old) return s
      // bonusToday do máy trẻ báo về, phụ huynh không sửa trực tiếp.
      const next = { ...a.policy, bonusToday: old.bonusToday }
      if (JSON.stringify(next) === JSON.stringify(old)) return s

      let state: AppState = { ...s, policies: { ...s.policies, [a.childId]: next } }
      for (const day of DAY_KEYS) {
        if (old.dailyQuota[day] !== next.dailyQuota[day]) {
          state = withAudit(state, {
            actor: 'parent',
            childId: a.childId,
            action: 'Đổi quota',
            detail: `${day}: ${formatDuration(old.dailyQuota[day])} → ${formatDuration(next.dailyQuota[day])}`,
          })
        }
      }
      const changed: [boolean, string][] = [
        [JSON.stringify(old.schedules) !== JSON.stringify(next.schedules) || old.reminderMinutes !== next.reminderMinutes, 'Đổi lịch tuần'],
        [JSON.stringify(old.apps) !== JSON.stringify(next.apps) || old.notifyNewApps !== next.notifyNewApps, 'Đổi quy tắc ứng dụng'],
        [old.domainMode !== next.domainMode || JSON.stringify(old.domains) !== JSON.stringify(next.domains), 'Đổi danh sách tên miền'],
        [
          JSON.stringify(old.categoryRules) !== JSON.stringify(next.categoryRules) || JSON.stringify(old.allowDomains) !== JSON.stringify(next.allowDomains),
          'Đổi nhóm tên miền',
        ],
        [
          JSON.stringify(old.groupBudgets ?? {}) !== JSON.stringify(next.groupBudgets ?? {}) ||
            JSON.stringify(old.quotaFreeGroups ?? []) !== JSON.stringify(next.quotaFreeGroups ?? []),
          'Đổi ngân sách nhóm ứng dụng',
        ],
        [JSON.stringify(old.blockedPaths ?? []) !== JSON.stringify(next.blockedPaths ?? []), 'Đổi danh sách đường dẫn'],
      ]
      for (const [isChanged, action] of changed) {
        if (isChanged) state = withAudit(state, { actor: 'parent', childId: a.childId, action, detail: '—' })
      }
      return { ...state, commands: toChild(state.commands, a.childId, { kind: 'policy' }) }
    }

    // ===== Lệnh xuống máy trẻ =====
    case 'advanceCommands': {
      let state = s
      let changed = false
      for (const command of s.commands) {
        if (command.state !== 'sent' && command.state !== 'received') continue
        const dev = state.devices.find((d) => d.id === command.deviceId)
        if (!dev || dev.status !== 'online') continue // máy offline thì lệnh đứng yên, chờ máy online lại
        changed = true

        if (command.state === 'sent') {
          state = { ...state, commands: state.commands.map((c) => (c.id === command.id ? { ...c, state: 'received' } : c)) }
          continue
        }
        state = { ...state, commands: state.commands.map((c) => (c.id === command.id ? { ...c, state: 'applied', appliedAt: state.now } : c)) }
        state = applyCommand(state, command, dev, withAudit)
      }
      return changed ? state : s
    }

    case 'cancelCommand': {
      const command = s.commands.find((c) => c.id === a.commandId)
      if (!command || command.state !== 'sent') return s
      const dev = device(command.deviceId)
      return withAudit(
        { ...s, commands: s.commands.map((c) => (c.id === command.id ? { ...c, state: 'cancelled' } : c)) },
        { actor: 'parent', childId: dev?.childId, action: 'Hủy lệnh', detail: KIND_LABEL[command.kind] },
      )
    }

    case 'retryCommand': {
      const command = s.commands.find((c) => c.id === a.commandId)
      if (!command || command.state !== 'failed') return s
      const dev = device(command.deviceId)
      if (!dev || !isDeviceActive(dev)) return s
      return withAudit(
        { ...s, commands: s.commands.map((c) => (c.id === command.id ? { ...c, state: 'sent', appliedAt: undefined } : c)) },
        { actor: 'parent', childId: dev.childId, action: 'Gửi lại lệnh', detail: KIND_LABEL[command.kind] },
      )
    }

    // ===== Thiết bị và dữ liệu =====
    case 'setDeviceOnline': {
      const dev = device(a.deviceId)
      if (!dev || !isDeviceActive(dev)) return s
      const status = a.online ? 'online' : 'offline'
      if (dev.status === status) return s
      return { ...s, devices: patchDevice(dev.id, { status, lastSeen: s.now }) }
    }

    case 'deleteChildData': {
      const child = s.children.find((c) => c.id === a.childId)
      if (!child) return s
      // Mọi máy đang hoạt động của trẻ đều phải xóa bản trên máy. Bản ghi xóa theo dõi lệnh của máy đầu tiên.
      const commands = toChild(s.commands, child.id, { kind: 'delete-data' })
      const command = commands[s.commands.length]
      const policy = s.policies[child.id]
      return withAudit(
        {
          ...s,
          // Xóa số liệu, yêu cầu, nhiệm vụ và giờ thưởng hôm nay; giữ quota, lịch, danh sách ứng dụng, tên miền và nhật ký truy cập.
          usage: { ...s.usage, [child.id]: [] },
          requests: s.requests.filter((r) => r.childId !== child.id),
          ...(s.missions ? { missions: s.missions.filter((m) => m.childId !== child.id) } : {}),
          ...(policy && policy.bonusToday !== 0 ? { policies: { ...s.policies, [child.id]: { ...policy, bonusToday: 0 } } } : {}),
          commands,
          deletions: [
            ...s.deletions,
            { childId: child.id, startedAt: s.now, serverDoneAt: s.now, ...(command ? { commandId: command.id } : {}) },
          ],
        },
        { actor: 'parent', childId: child.id, action: 'Xóa toàn bộ dữ liệu', detail: child.name },
      )
    }

    case 'removeDevice': {
      const dev = device(a.deviceId)
      if (!dev || isDeviceActive(dev)) return s // máy đang hoạt động thì phải thu hồi hoặc gỡ app trước
      return withAudit(
        {
          ...s,
          devices: s.devices.filter((d) => d.id !== dev.id),
          requests: s.requests.filter((r) => !(r.deviceId === dev.id && r.status === 'pending')),
          pairing: s.pairing?.deviceId === dev.id ? undefined : s.pairing,
        },
        { actor: 'parent', childId: dev.childId, action: 'Xóa thiết bị khỏi danh sách', detail: dev.name },
      )
    }

    case 'updateChild': {
      const child = s.children.find((c) => c.id === a.childId)
      const name = a.name.trim()
      const thisYear = Number(dateOf(s.now).slice(0, 4))
      if (!child || !name || !Number.isInteger(a.birthYear) || a.birthYear < MIN_BIRTH_YEAR || a.birthYear > thisYear) return s
      if (child.name === name && child.birthYear === a.birthYear) return s
      return withAudit(
        { ...s, children: s.children.map((c) => (c.id === child.id ? { ...c, name, birthYear: a.birthYear } : c)) },
        { actor: 'parent', childId: child.id, action: 'Sửa thông tin trẻ', detail: `${child.name} → ${name} · sinh năm ${a.birthYear}` },
      )
    }

    case 'exportReport': {
      const child = s.children.find((c) => c.id === a.childId)
      if (!child) return s
      return withAudit(s, { actor: 'parent', childId: child.id, action: 'Xuất báo cáo', detail: `${child.name} · ${a.range} ngày · ${a.format.toUpperCase()}` })
    }

    case 'logView': {
      const child = s.children.find((c) => c.id === a.childId)
      if (!child) return s
      const entry: Omit<AuditEntry, 'id' | 'at'> =
        a.what === 'Báo cáo'
          ? { actor: 'parent', childId: child.id, action: 'Xem báo cáo', detail: `${child.name} · ${a.range ?? 7} ngày` }
          : { actor: 'parent', childId: child.id, action: 'Xem nhật ký truy cập', detail: '—' }
      // Cùng một lượt xem lặp lại trong vòng 1 phút (ví dụ màn hình vẽ lại) chỉ ghi một lần.
      const last = s.audit.at(-1)
      if (
        last &&
        last.actor === entry.actor &&
        last.childId === entry.childId &&
        last.action === entry.action &&
        last.detail === entry.detail &&
        addMinutes(last.at, 1) > s.now
      ) {
        return s
      }
      return withAudit(s, entry)
    }

    // ===== Ghép nối =====
    case 'startPairing': {
      const name = a.childName.trim()
      const devName = a.deviceName.trim()
      const thisYear = Number(dateOf(s.now).slice(0, 4))
      if (!name || !devName || !Number.isInteger(a.birthYear) || a.birthYear < MIN_BIRTH_YEAR || a.birthYear > thisYear) return s

      let state = s
      let childId = a.childId
      if (childId && !s.children.some((c) => c.id === childId)) return s
      if (!childId) {
        childId = ids('child', s.children)
        state = {
          ...state,
          children: [...state.children, { id: childId, name, birthYear: a.birthYear }],
          policies: { ...state.policies, [childId]: createDefaultPolicy() },
          usage: { ...state.usage, [childId]: [] },
        }
      }
      const deviceId = ids('device', state.devices)
      const code = makeCode(`${s.now}|${deviceId}|${s.audit.length}`)
      state = {
        ...state,
        devices: [
          ...state.devices,
          { id: deviceId, childId, name: devName, os: a.os, status: 'pending', lastSeen: '', consent: { parentAt: s.now } },
        ],
        pairing: { code, expiresAt: addMinutes(s.now, 10), childId, deviceId, state: 'waiting' },
      }
      return withAudit(state, { actor: 'parent', childId, action: 'Đồng ý ghép nối', detail: devName })
    }

    case 'regeneratePairingCode': {
      const target = a.deviceId ?? s.pairing?.deviceId
      const dev = target ? device(target) : undefined
      if (!dev || dev.status !== 'pending') return s
      if (s.pairing?.deviceId === dev.id && s.pairing.state === 'child-agreed') return s
      let attempt = s.audit.length
      let code = makeCode(`${s.now}|${dev.id}|${attempt}`)
      while (code === s.pairing?.code) {
        attempt += 1
        code = makeCode(`${s.now}|${dev.id}|${attempt}`)
      }
      return {
        ...s,
        pairing: { code, expiresAt: addMinutes(s.now, 10), childId: dev.childId, deviceId: dev.id, state: 'waiting' },
      }
    }

    // Máy của trẻ nhập mã. Sai mã hoặc hết hạn thì báo lỗi rõ ràng thay vì im lặng.
    case 'enterPairingCode': {
      const p = s.pairing
      if (!p || p.state === 'child-agreed' || p.state === 'child-declined') return s
      let error: string | undefined
      if (s.now > p.expiresAt) error = 'Mã đã hết hạn. Nhờ bố mẹ tạo mã mới.'
      else if (normalizePairingCode(a.code) !== p.code) error = 'Mã chưa đúng. Kiểm tra lại 8 ký tự.'
      if (error) return error === p.error ? s : { ...s, pairing: { ...p, error } }
      const { error: _cleared, ...rest } = p
      return { ...s, pairing: { ...rest, state: 'code-entered' } }
    }

    case 'childConsent': {
      const p = s.pairing
      if (!p || p.state !== 'code-entered') return s
      const dev = device(p.deviceId)
      if (!dev) return s
      if (!a.agree) {
        return withAudit(
          { ...s, pairing: { ...p, state: 'child-declined' } },
          { actor: 'child', childId: p.childId, action: 'Không đồng ý ghép nối', detail: dev.name },
        )
      }
      return withAudit(
        {
          ...s,
          devices: patchDevice(dev.id, { status: 'online', lastSeen: s.now, consent: { ...dev.consent, childAt: s.now } }),
          pairing: { ...p, state: 'child-agreed' },
          policies: s.policies[p.childId] ? s.policies : { ...s.policies, [p.childId]: createDefaultPolicy() },
          usage: s.usage[p.childId] ? s.usage : { ...s.usage, [p.childId]: [] },
        },
        { actor: 'child', childId: p.childId, action: 'Đồng ý ghép nối', detail: dev.name },
      )
    }

    case 'cancelPairing': {
      const p = s.pairing
      if (!p) return s
      const dev = device(p.deviceId)
      const dropDevice = dev?.status === 'pending' && !dev.consent.childAt
      return withAudit(
        {
          ...s,
          pairing: undefined,
          devices: dropDevice ? s.devices.filter((d) => d.id !== p.deviceId) : s.devices,
        },
        { actor: 'parent', childId: p.childId, action: 'Hủy ghép nối', detail: dev?.name ?? '—' },
      )
    }

    // ===== Công cụ demo =====
    case 'demoAddUsage': {
      const dev = device(a.deviceId)
      if (!dev || !isDeviceActive(dev) || !Number.isInteger(a.minutes) || a.minutes < 1 || a.minutes > 600) return s
      return addUsage(s, dev.childId, a.minutes)
    }

    case 'demoUseAllQuota': {
      const dev = device(a.deviceId)
      if (!dev || !isDeviceActive(dev)) return s
      const left = remainingToday(s, dev.childId)
      return left > 0 ? addUsage(s, dev.childId, left) : s
    }

    case 'demoSetNow': {
      if (!isValidIso(a.iso) || a.iso === s.now) return s
      const newDay = dateOf(a.iso) !== dateOf(s.now)
      return {
        ...s,
        now: a.iso,
        // Sang ngày mới thì số phút được cho thêm của hôm qua không còn hiệu lực.
        policies: newDay
          ? Object.fromEntries(Object.entries(s.policies).map(([id, p]) => [id, { ...p, bonusToday: 0 }]))
          : s.policies,
      }
    }

    // ===== Tài khoản =====
    case 'register': {
      const phone = digitsOnly(a.phone)
      const username = a.username.trim()
      if (validatePhone(phone) || validateUsername(username, s.accounts) || validatePassword(a.password)) return s
      if (s.accounts.some((x) => x.phone === phone)) return s
      return {
        ...s,
        accounts: [...s.accounts, { phone, username, password: a.password, displayName: username }],
        sessionUser: username,
      }
    }

    case 'login': {
      const account = findAccount(s.accounts, a.username)
      if (!account || s.sessionUser === account.username) return s
      return { ...s, sessionUser: account.username }
    }

    case 'googleSignIn': {
      const email = a.email.trim().toLowerCase()
      if (!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(email)) return s
      const existing = s.accounts.find((x) => x.googleEmail?.toLowerCase() === email)
      if (existing) return { ...s, sessionUser: existing.username }
      if (!a.create) return s
      return {
        ...s,
        accounts: [...s.accounts, { phone: '', username: email, googleEmail: email, displayName: email.split('@')[0]! }],
        sessionUser: email,
      }
    }

    case 'resetPassword': {
      const account = findAccount(s.accounts, a.username)
      if (!account || validatePassword(a.password)) return s
      return {
        ...s,
        accounts: s.accounts.map((x) => (x === account ? { ...x, password: a.password } : x)),
        sessionUser: undefined, // đổi mật khẩu thì các phiên cũ bị đăng xuất, phải đăng nhập lại
      }
    }

    case 'logout':
      return s.sessionUser === undefined ? s : { ...s, sessionUser: undefined }
  }
}

function describeRequest(req: ChildRequest, appName: string): string {
  if (req.kind === 'time') return `+${req.minutes} phút · ${req.reason ?? ''}`.replace(/ · $/, '')
  if (req.kind === 'app') return `${appName} · ${req.minutes} phút`
  if (req.kind === 'site') return req.domain ?? '—'
  return 'Thu hồi đồng thuận'
}

/** Cộng số phút dùng vào "Trình duyệt" của hôm nay (cho Công cụ demo). */
function addUsage(s: AppState, childId: string, minutes: number): AppState {
  const date = dateOf(s.now)
  const days = s.usage[childId] ?? []
  const today: UsageDay = days.find((d) => d.date === date) ?? { date, byApp: {}, byDomain: {} }
  const updated: UsageDay = { ...today, byApp: { ...today.byApp, 'app-browser': (today.byApp['app-browser'] ?? 0) + minutes } }
  const policy = s.policies[childId]
  return {
    ...s,
    usage: { ...s.usage, [childId]: [...days.filter((d) => d.date !== date), updated].sort((x, y) => x.date.localeCompare(y.date)) },
    policies:
      policy && !policy.apps.some((x) => x.id === 'app-browser')
        ? {
            ...s.policies,
            [childId]: { ...policy, apps: [...policy.apps, { id: 'app-browser', name: 'Trình duyệt', group: 'Công cụ', rule: 'allow' }] },
          }
        : s.policies,
  }
}

/** Việc máy trẻ làm khi một lệnh được áp dụng xong. */
function applyCommand(
  s: AppState,
  command: Command,
  dev: Device,
  withAudit: (state: AppState, entry: Omit<AuditEntry, 'id' | 'at'>) => AppState,
): AppState {
  const policy = s.policies[dev.childId]
  switch (command.kind) {
    case 'grant-time':
      if (!policy) return s
      // Cùng một lần cộng giờ đã có máy khác áp dụng: máy này tự cộng giờ của nó, giờ thưởng chung không cộng thêm.
      if (command.grantId && s.commands.some((c) => c.id !== command.id && c.grantId === command.grantId && c.state === 'applied')) return s
      return {
        ...s,
        policies: { ...s.policies, [dev.childId]: { ...policy, bonusToday: policy.bonusToday + (command.minutes ?? 0) } },
      }
    case 'open-site': {
      if (!policy || !command.domain) return s
      return { ...s, policies: { ...s.policies, [dev.childId]: openSite(policy, s.domainCategories, command.domain) } }
    }
    case 'delete-data':
      return withAudit(s, { actor: 'system', childId: dev.childId, action: 'Máy trẻ đã xóa dữ liệu', detail: dev.name })
    case 'policy':
      return withAudit(s, { actor: 'system', childId: dev.childId, action: 'Gửi chính sách mới', detail: dev.name })
    case 'lock-now':
    case 'unlock':
      return { ...s, devices: s.devices.map((d) => (d.id === dev.id ? { ...d, parentLocked: command.kind === 'lock-now' } : d)) }
    case 'pause':
    case 'resume': {
      // Tính từ lúc máy áp dụng, giống agent và máy chủ.
      const pausedUntil = command.kind === 'pause' ? addMinutes(s.now, command.minutes ?? PAUSE_MINUTES) : undefined
      return { ...s, devices: s.devices.map((d) => (d.id === dev.id ? { ...d, pausedUntil } : d)) }
    }
    default:
      return s
  }
}
