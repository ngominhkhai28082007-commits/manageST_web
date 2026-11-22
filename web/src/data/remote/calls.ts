import type { Action } from '../actions.ts'
import { remainingToday } from '../selectors.ts'
import type { AppState, Policy } from '../types.ts'

/** Một lệnh gọi API: phương thức, đường dẫn và (nếu có) nội dung gửi đi. */
export type Call = { method: 'GET' | 'POST' | 'PUT' | 'PATCH' | 'DELETE'; path: string; body?: unknown }

const enc = encodeURIComponent

/** Máy chủ từ chối trường lạ, và `bonusToday` là kết quả máy chủ tự tính, không phải thứ phụ huynh gửi lên. */
export function policyBody(policy: Policy): Omit<Policy, 'bonusToday'> {
  const { bonusToday: _ignored, ...rest } = policy
  return rest
}

/** Lọc các trường rỗng để không gửi "undefined" lên máy chủ. */
function compact(obj: Record<string, unknown>): Record<string, unknown> {
  return Object.fromEntries(Object.entries(obj).filter(([, v]) => v !== undefined && v !== ''))
}

/**
 * Hành động của PHỤ HUYNH -> lệnh gọi API.
 * Trả `null` nếu hành động không có lệnh gọi (chỉ đổi giao diện, hoặc không thuộc về phụ huynh).
 */
export function parentCall(action: Action, state: AppState): Call | null {
  switch (action.type) {
    case 'approveRequest': {
      const request = state.requests.find((r) => r.id === action.requestId)
      // Xin mở trang web không có số phút; gửi minutes lên sẽ bị coi là sai.
      const minutes = request?.kind === 'site' ? undefined : action.minutes
      return { method: 'POST', path: `/requests/${enc(action.requestId)}/approve`, body: compact({ minutes, message: action.message }) }
    }
    case 'rejectRequest':
      return { method: 'POST', path: `/requests/${enc(action.requestId)}/reject`, body: compact({ message: action.message }) }
    case 'confirmRevoke':
      return { method: 'POST', path: `/requests/${enc(action.requestId)}/confirm-revoke` }
    case 'revokeDevice':
      return { method: 'POST', path: `/devices/${enc(action.deviceId)}/revoke` }
    case 'unlinkDevice':
    case 'removeDevice':
      return { method: 'DELETE', path: `/devices/${enc(action.deviceId)}` }
    case 'lockDevice':
      return { method: 'POST', path: `/devices/${enc(action.deviceId)}/lock` }
    case 'unlockDevice':
      return { method: 'POST', path: `/devices/${enc(action.deviceId)}/unlock` }
    case 'assignMission':
      return { method: 'POST', path: `/children/${enc(action.childId)}/missions`, body: { title: action.title.trim(), minutes: action.minutes } }
    case 'approveMission':
      return { method: 'POST', path: `/missions/${enc(action.missionId)}/approve` }
    case 'returnMission':
      return { method: 'POST', path: `/missions/${enc(action.missionId)}/return` }
    case 'cancelMission':
      return { method: 'DELETE', path: `/missions/${enc(action.missionId)}` }
    case 'pauseDevice':
      return { method: 'POST', path: `/devices/${enc(action.deviceId)}/pause` }
    case 'resumeDevice':
      return { method: 'POST', path: `/devices/${enc(action.deviceId)}/resume` }
    case 'addBonusTime':
      return { method: 'POST', path: `/policy/${enc(action.childId)}/bonus`, body: { minutes: action.minutes } }
    case 'savePolicy':
      return { method: 'PUT', path: `/policy/${enc(action.childId)}`, body: policyBody(action.policy) }
    case 'cancelCommand':
      return { method: 'POST', path: `/commands/${enc(action.commandId)}/cancel` }
    case 'retryCommand':
      return { method: 'POST', path: `/commands/${enc(action.commandId)}/retry` }
    case 'deleteChildData':
      return { method: 'DELETE', path: `/children/${enc(action.childId)}/data` }
    case 'updateChild':
      return { method: 'PATCH', path: `/children/${enc(action.childId)}`, body: { name: action.name, birthYear: action.birthYear } }
    case 'exportReport':
      return { method: 'POST', path: `/reports/${enc(action.childId)}/export?range=${action.range}&format=${action.format}` }
    case 'logView':
      // Mở báo cáo hoặc nhật ký là một lần "xem": chính máy chủ ghi dấu vết cho trẻ thấy, trước khi trả dữ liệu.
      return action.what === 'Báo cáo'
        ? { method: 'GET', path: `/reports/${enc(action.childId)}?range=${action.range === 30 ? 30 : 7}` }
        : { method: 'GET', path: `/audit?childId=${enc(action.childId)}&pageSize=1` }
    case 'startPairing':
      return {
        method: 'POST',
        path: '/enroll/start',
        body: compact({
          childId: action.childId,
          childName: action.childName,
          birthYear: action.birthYear,
          deviceName: action.deviceName,
          os: action.os,
          // Giao diện chỉ cho tạo mã sau khi phụ huynh đã tích "Tôi đã đọc và đồng ý"; máy chủ vẫn đòi xác nhận này.
          parentAgrees: true,
        }),
      }
    case 'regeneratePairingCode': {
      const deviceId = action.deviceId ?? state.pairing?.deviceId
      return deviceId ? { method: 'POST', path: `/enroll/${enc(deviceId)}/regenerate` } : null
    }
    case 'cancelPairing':
      return state.pairing ? { method: 'DELETE', path: `/enroll/${enc(state.pairing.deviceId)}` } : null
    default:
      return null
  }
}

/** Tên ứng dụng dùng cho các nút "Cộng 15 phút" của Công cụ demo: ứng dụng đầu tiên đang được phép, hoặc một tên mặc định. */
export function demoAppName(state: AppState, childId: string): string {
  const app = state.policies[childId]?.apps.find((a) => a.rule !== 'block')
  return app?.id ?? 'Ứng dụng thử'
}

let eventCounter = 0
/** Mã sự kiện do chính máy tạo ra: gửi lại cùng mã (mất mạng, thử lại) thì máy chủ nhận ra và không đếm trùng. */
function newEventId(): string {
  eventCounter += 1
  return `web-${Date.now().toString(36)}-${eventCounter}`
}

/** Giờ UTC dạng ISO có chữ Z, như máy chủ yêu cầu cho sự kiện. */
function nowUtc(): string {
  return new Date().toISOString().replace(/\.\d{3}Z$/, 'Z')
}

/**
 * Hành động của MÁY TRẺ -> lệnh gọi API (dùng token thiết bị).
 * `demoAddUsage` và `demoUseAllQuota` giả vai agent: gửi sự kiện "đã dùng N phút" lên như agent thật vẫn làm.
 */
export function deviceCall(action: Action, state: AppState): Call | null {
  const usageEvent = (childId: string, minutes: number): Call => ({
    method: 'POST',
    path: '/events',
    body: { events: [{ clientEventId: newEventId(), at: nowUtc(), kind: 'app', name: demoAppName(state, childId), minutes }] },
  })
  switch (action.type) {
    case 'sendTimeRequest':
      return { method: 'POST', path: '/requests', body: compact({ kind: 'time', minutes: action.minutes, reason: action.reason, note: action.note }) }
    case 'sendAppRequest':
      return { method: 'POST', path: '/requests', body: { kind: 'app', appId: action.appId, minutes: action.minutes, reason: action.reason } }
    case 'sendSiteRequest':
      return { method: 'POST', path: '/requests', body: { kind: 'site', domain: action.domain } }
    case 'sendRevokeRequest':
      return { method: 'POST', path: '/requests', body: compact({ kind: 'revoke', note: action.note }) }
    case 'cancelRequest':
      return { method: 'POST', path: `/requests/${enc(action.requestId)}/cancel` }
    case 'missionDone':
      return { method: 'POST', path: `/missions/${enc(action.missionId)}/done` }
    case 'uninstallApp':
      return { method: 'POST', path: '/devices/self/uninstall' }
    case 'demoAddUsage': {
      const device = state.devices.find((d) => d.id === action.deviceId)
      return device ? usageEvent(device.childId, action.minutes) : null
    }
    case 'demoUseAllQuota': {
      const device = state.devices.find((d) => d.id === action.deviceId)
      const left = device ? remainingToday(state, device.childId) : 0
      return device && left > 0 ? usageEvent(device.childId, left) : null
    }
    default:
      return null
  }
}
