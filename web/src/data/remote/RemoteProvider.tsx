import { CloudOff } from 'lucide-react'
import { useCallback, useEffect, useMemo, useRef, useState } from 'react'
import type { ReactNode } from 'react'
import { WS_URL } from '../../api/config.ts'
import { ApiError, api, deviceAccessToken } from '../../api/http.ts'
import { deviceCreds, DEVICE_CREDS_KEY, PARENT_SESSION, parentToken, PARENT_TOKEN_KEY, selectedChild } from '../../api/session.ts'
import type { DeviceCreds } from '../../api/session.ts'
import { Button } from '../../components/ui/Button.tsx'
import { Card } from '../../components/ui/Card.tsx'
import { EmptyState } from '../../components/ui/EmptyState.tsx'
import type { Action } from '../actions.ts'
import { reducer } from '../reducer.ts'
import { isDeviceActive } from '../selectors.ts'
import type { AppState } from '../types.ts'
import { StoreContext } from '../useStore.ts'
import { deviceCall, parentCall } from './calls.ts'
import { emptyState, pickChild, shareStructure } from './snapshot.ts'
import { RemoteContext } from './useRemote.ts'
import type { Remote } from './useRemote.ts'

/** Hỏi lại máy chủ để vẽ lại giao diện (polling). Đủ nhanh để hai tab "thấy nhau" gần như tức thì. */
const POLL_MS = 2500
/** Agent báo "còn sống" và hỏi lệnh. Bản thật là 60 giây (Architecture.md); bản trình bày rút ngắn để thấy kết quả nhanh. */
const HEARTBEAT_MS = 10_000
/** Mỗi nấc của lệnh (Đã gửi, Máy trẻ đã nhận, Đã áp dụng) cách nhau chừng này để người xem kịp thấy từng nấc. */
const COMMAND_STEP_MS = 600
/** Giữ kênh WebSocket sống: gửi "ping", máy chủ đáp "pong". */
const PING_MS = 30_000
const RECONNECT_MS = 3000
const NOTICE_MS = 6000

type Kind = 'parent' | 'device'
type Heartbeat = { commands: Array<{ id: string; state: string }> }

const sleep = (ms: number) => new Promise<void>((resolve) => window.setTimeout(resolve, ms))

/**
 * Những hành động mà kết quả do MÁY CHỦ quyết định (mã ghép nối, tên ứng dụng mới gặp...) nên không được đoán trước trên giao diện.
 * Các hành động khác được cập nhật ngay cho mượt, rồi bản của máy chủ thay vào.
 */
const SERVER_DECIDES = new Set<Action['type']>(['startPairing', 'regeneratePairingCode', 'demoAddUsage', 'demoUseAllQuota'])

function readCreds(kind: Kind): DeviceCreds | null {
  if (kind === 'device') return deviceCreds.get()
  const token = parentToken.get()
  return token ? { token, deviceId: '' } : null
}

/**
 * Kho dữ liệu nói chuyện với OGK-Server thật, thay cho "máy chủ giả" trong trình duyệt.
 *
 * - Đọc: cứ vài giây hỏi `/sync/parent` (phụ huynh) hoặc `/sync/device` (máy trẻ), nhận về đúng hình dạng AppState.
 * - Ghi: mỗi hành động của giao diện thành một lệnh gọi REST. Giao diện được cập nhật NGAY (lạc quan), sau đó thay bằng
 *   bản máy chủ trả về; nếu máy chủ từ chối thì bản của máy chủ thắng và có thông báo lỗi.
 * - Máy trẻ (`kind="device"`) còn đóng vai agent: heartbeat, nhận lệnh qua WebSocket rồi xác nhận từng nấc.
 */
export function RemoteProvider({ kind, children }: { kind: Kind; children: ReactNode }) {
  const [creds, setCreds] = useState<DeviceCreds | null>(() => readCreds(kind))
  const [state, setState] = useState<AppState>(emptyState)
  const [ready, setReady] = useState(() => readCreds(kind) === null)
  const [offline, setOffline] = useState(false)
  const [notice, setNotice] = useState<string | null>(null)
  const [agentOnline, setAgentOnline] = useState(true)

  const token = creds?.token ?? null
  const stateRef = useRef(state)
  const inflight = useRef(0)
  const sequence = useRef(0)
  const wantDays = useRef(7)
  const selected = useRef(selectedChild.get())
  useEffect(() => {
    stateRef.current = state
  }, [state])

  const snapshotPath = kind === 'parent' ? () => `/sync/parent?usageDays=${wantDays.current}` : () => '/sync/device'

  const accept = useCallback((snapshot: AppState) => {
    setState((prev) => shareStructure(prev, { ...snapshot, selectedChildId: pickChild(snapshot, selected.current) }))
  }, [])

  const dropCreds = useCallback(
    (message: string | null) => {
      if (kind === 'parent') parentToken.clear()
      else deviceCreds.clear()
      setCreds(null)
      setState(emptyState())
      setReady(true)
      setNotice(message)
    },
    [kind],
  )

  const sync = useCallback(async () => {
    if (!token) return
    const mine = ++sequence.current
    try {
      const snapshot = await api<AppState>('GET', snapshotPath(), { token })
      // Có thay đổi đang gửi đi, hoặc đã có lần hỏi mới hơn: bỏ bản này để giao diện không giật lùi.
      if (inflight.current > 0 || mine !== sequence.current) return
      accept(snapshot)
      setOffline(false)
      setReady(true)
    } catch (error) {
      if (error instanceof ApiError && error.status === 401) {
        dropCreds(kind === 'parent' ? 'Phiên đăng nhập đã hết hạn. Hãy đăng nhập lại.' : 'Máy này không còn được ghép nối. Hãy ghép nối lại.')
      } else {
        setOffline(true)
      }
    }
    // snapshotPath chỉ đọc ref, nên không cần đưa vào danh sách phụ thuộc
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [token, accept, dropCreds, kind])

  // Hỏi định kỳ, và hỏi ngay khi người dùng quay lại tab.
  useEffect(() => {
    if (!token) return
    void sync()
    const timer = window.setInterval(() => {
      if (!document.hidden) void sync()
    }, POLL_MS)
    const onVisible = () => {
      if (!document.hidden) void sync()
    }
    document.addEventListener('visibilitychange', onVisible)
    return () => {
      window.clearInterval(timer)
      document.removeEventListener('visibilitychange', onVisible)
    }
  }, [token, sync])

  // Tab khác đăng nhập / đăng xuất / ghép nối thì tab này theo.
  useEffect(() => {
    const onStorage = (e: StorageEvent) => {
      if (e.key !== null && e.key !== PARENT_TOKEN_KEY && e.key !== DEVICE_CREDS_KEY) return
      const next = readCreds(kind)
      setCreds(next)
      if (next === null) {
        setState(emptyState())
        setReady(true)
      }
    }
    window.addEventListener('storage', onStorage)
    return () => window.removeEventListener('storage', onStorage)
  }, [kind])

  useEffect(() => {
    if (!notice) return
    const timer = window.setTimeout(() => setNotice(null), NOTICE_MS)
    return () => window.clearTimeout(timer)
  }, [notice])

  // ---- Agent trên máy trẻ -------------------------------------------------------------------------------------
  const deviceActive = kind === 'device' && state.devices[0] !== undefined && isDeviceActive(state.devices[0])
  useEffect(() => {
    if (kind !== 'device' || !token || !agentOnline || !deviceActive) return
    let closed = false
    const processing = new Set<string>()

    const ack = (id: string, next: 'received' | 'applied') => api('POST', `/commands/${encodeURIComponent(id)}/ack`, { token, body: { state: next } })

    const applyCommand = async (command: { id: string; state: string }) => {
      try {
        if (command.state === 'sent') await ack(command.id, 'received')
        await sleep(COMMAND_STEP_MS)
        await ack(command.id, 'applied')
      } catch {
        // Lệnh đã bị hủy hoặc đổi nấc ở nơi khác: lần heartbeat sau sẽ cho biết trạng thái đúng.
      } finally {
        processing.delete(command.id)
        if (!closed) void sync()
      }
    }

    const beat = async () => {
      try {
        const reply = await api<Heartbeat>('POST', '/events/heartbeat', { token, body: {} })
        for (const command of reply.commands) {
          if (processing.has(command.id)) continue
          processing.add(command.id)
          void applyCommand(command)
        }
      } catch (error) {
        if (error instanceof ApiError && error.status === 403) void sync() // bị thu hồi / gỡ: dừng ngay và cập nhật màn hình
      }
    }

    // Kênh WebSocket chỉ là "chuông báo": có lệnh mới thì chuông reo, agent tự hỏi lại qua HTTPS để lấy nội dung.
    let socket: WebSocket | null = null
    let pingTimer: number | undefined
    let retryTimer: number | undefined
    const connect = async () => {
      let access: string
      try {
        access = await deviceAccessToken(token) // kênh chuông cũng dùng token truy cập 15 phút, xin mới mỗi lần nối
      } catch {
        if (!closed) retryTimer = window.setTimeout(() => void connect(), RECONNECT_MS)
        return
      }
      if (closed) return
      socket = new WebSocket(`${WS_URL}/ws/agent?token=${encodeURIComponent(access)}`)
      socket.onopen = () => {
        window.clearInterval(pingTimer)
        pingTimer = window.setInterval(() => socket?.send('ping'), PING_MS)
      }
      socket.onmessage = (event) => {
        if (event.data !== 'pong') void beat()
      }
      socket.onclose = () => {
        window.clearInterval(pingTimer)
        if (!closed) retryTimer = window.setTimeout(() => void connect(), RECONNECT_MS)
      }
    }

    void beat()
    const heartbeatTimer = window.setInterval(() => void beat(), HEARTBEAT_MS)
    void connect()
    return () => {
      closed = true
      window.clearInterval(heartbeatTimer)
      window.clearInterval(pingTimer)
      window.clearTimeout(retryTimer)
      socket?.close()
    }
  }, [kind, token, agentOnline, deviceActive, sync])

  // ---- Ghi dữ liệu ---------------------------------------------------------------------------------------------
  const signOut = useCallback(() => {
    // Đăng xuất là hủy phiên phía máy chủ (đề F5.2), không chỉ quên ở trình duyệt. Mất mạng thì vẫn quên ở đây; cookie hết hạn sau 12 giờ.
    if (kind === 'parent' && token === PARENT_SESSION) void api('POST', '/auth/logout', { token }).catch(() => undefined)
    dropCreds(null)
  }, [dropCreds, kind, token])

  const run = useCallback(
    async (action: Action) => {
      const current = stateRef.current
      switch (action.type) {
        case 'selectChild':
          selected.current = action.childId
          selectedChild.set(action.childId)
          setState((s) => (s.children.some((c) => c.id === action.childId) ? { ...s, selectedChildId: action.childId } : s))
          return
        case 'logout':
          signOut()
          return
        case 'setDeviceOnline':
          setAgentOnline(action.online)
          return
      }
      const call = kind === 'parent' ? parentCall(action, current) : deviceCall(action, current)
      if (!call || !token) return

      inflight.current += 1
      if (!SERVER_DECIDES.has(action.type)) setState((s) => reducer(s, action))
      try {
        await api(call.method, call.path, { token, body: call.body })
        if (action.type === 'logView' && action.what === 'Báo cáo' && action.range === 30) wantDays.current = 30
      } catch (error) {
        setNotice(error instanceof ApiError ? error.message : 'Không thực hiện được. Hãy thử lại.')
        if (error instanceof ApiError && error.status === 401) dropCreds('Phiên đăng nhập đã hết hạn. Hãy đăng nhập lại.')
      } finally {
        inflight.current -= 1
      }
      await sync()
    },
    [kind, token, sync, signOut, dropCreds],
  )

  const dispatch = useCallback((action: Action) => void run(action), [run])

  const signIn = useCallback(
    async () => {
      parentToken.set()
      const snapshot = await api<AppState>('GET', `/sync/parent?usageDays=${wantDays.current}`, { token: PARENT_SESSION })
      accept(snapshot)
      setCreds({ token: PARENT_SESSION, deviceId: '' })
      setOffline(false)
      setReady(true)
    },
    [accept],
  )

  const pair = useCallback(
    async (next: DeviceCreds) => {
      deviceCreds.set(next)
      const snapshot = await api<AppState>('GET', '/sync/device', { token: next.token })
      accept(snapshot)
      setCreds(next)
      setAgentOnline(true)
      setOffline(false)
      setReady(true)
    },
    [accept],
  )

  const uninstallByParent = useCallback(
    async (password: string, totpCode?: string) => {
      await api('POST', '/devices/self/uninstall-by-parent', { token, body: { password, ...(totpCode ? { totpCode } : {}) } })
      await sync()
    },
    [token, sync],
  )

  const store = useMemo(() => ({ state, dispatch }), [state, dispatch])
  const remote = useMemo<Remote>(
    () => ({ kind, signIn, signOut, pair, forgetDevice: signOut, uninstallByParent, paired: creds !== null, agentOnline }),
    [kind, signIn, signOut, pair, uninstallByParent, creds, agentOnline],
  )

  if (token && !ready) {
    return (
      <main className="grid min-h-screen place-items-center bg-desk p-6">
        <Card className="w-[440px]">
          {offline ? (
            <EmptyState
              icon={CloudOff}
              title="Không kết nối được máy chủ"
              action={
                <Button variant="primary" onClick={() => void sync()}>
                  Thử lại
                </Button>
              }
            >
              Kiểm tra máy chủ đã chạy chưa và mạng có ổn không, rồi thử lại.
            </EmptyState>
          ) : (
            <p role="status" className="py-10 text-center text-sm text-muted">
              Đang tải dữ liệu…
            </p>
          )}
        </Card>
      </main>
    )
  }

  return (
    <StoreContext.Provider value={store}>
      <RemoteContext.Provider value={remote}>
        {children}
        {(offline || notice) && (
          <div
            role="status"
            className="fixed bottom-4 left-1/2 z-50 flex max-w-[calc(100vw-32px)] -translate-x-1/2 animate-menu-in items-center gap-2.5 rounded-control border border-axis bg-surface px-4 py-2.5 text-[13px] font-semibold shadow-float"
          >
            <CloudOff className="size-4 shrink-0 text-danger" aria-hidden />
            {offline ? 'Mất kết nối với máy chủ, đang thử lại…' : notice}
          </div>
        )}
      </RemoteContext.Provider>
    </StoreContext.Provider>
  )
}
