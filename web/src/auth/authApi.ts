import { useMemo } from 'react'
import { IS_REMOTE } from '../api/config.ts'
import { ApiError, api } from '../api/http.ts'
import { useRemote } from '../data/remote/useRemote.ts'
import type { Remote } from '../data/remote/useRemote.ts'
import type { Store } from '../data/useStore.ts'
import { useStore } from '../data/useStore.ts'
import { findAccount, validateRegister, verifyLogin } from '../data/validation.ts'
import type { RegisterErrors, RegisterForm } from '../data/validation.ts'

/** Bản "máy chủ giả" chờ một chút cho giống mạng thật, để người dùng thấy trạng thái "Đang đăng nhập…". */
const FAKE_DELAY_MS = 700
const sleep = (ms: number) => new Promise<void>((resolve) => window.setTimeout(resolve, ms))

/** Tài khoản bật xác thực hai bước: "required" là chưa gửi mã, "wrong" là mã sai hoặc đã dùng. */
export type TotpStep = 'required' | 'wrong'
export type LoginResult = { ok: true } | { ok: false; message: string; title?: string; totp?: TotpStep }
export type RegisterResult = { ok: true } | { ok: false; errors?: RegisterErrors; failure?: string }
export type GoogleResult = 'ok' | 'not-found' | { error: string; totp?: TotpStep }
export type ForgotResult = { ok: true; devCode?: string } | { ok: false; message: string }
export type VerifyResult = { ok: true; resetToken?: string } | { ok: false; message: string }
export type ResetResult = { ok: true } | { ok: false; message: string }

/**
 * Mọi thao tác tài khoản màn hình cần. Có hai bản cài đặt với cùng hình dạng:
 * "máy chủ giả" (trong trình duyệt) và máy chủ thật (gọi /auth/...), nên các màn đăng nhập không cần biết đang chạy bản nào.
 */
export type AuthApi = {
  /** `totpCode`: mã 6 số của ứng dụng xác thực, chỉ khi máy chủ đã báo tài khoản bật xác thực hai bước. */
  login: (id: string, password: string, totpCode?: string) => Promise<LoginResult>
  register: (form: RegisterForm) => Promise<RegisterResult>
  google: (email: string, create: boolean, totpCode?: string) => Promise<GoogleResult>
  forgot: (id: string) => Promise<ForgotResult>
  verifyCode: (id: string, code: string) => Promise<VerifyResult>
  resetPassword: (id: string, resetToken: string | undefined, password: string) => Promise<ResetResult>
}

/** Máy chủ đặt cookie phiên HttpOnly; thân trả về có mã phiên cho công cụ, web không giữ nó (đề F5.2). */
type TokenReply = { csrfToken: string }

function localAuth({ state, dispatch }: Store): AuthApi {
  return {
    async login(id, password) {
      const account = verifyLogin(state.accounts, id, password)
      await sleep(FAKE_DELAY_MS)
      if (account) {
        dispatch({ type: 'login', username: account.username })
        return { ok: true }
      }
      // Tài khoản tạo bằng Google không có mật khẩu riêng: nói rõ để người dùng không loay hoay thử mật khẩu.
      const found = findAccount(state.accounts, id)
      return {
        ok: false,
        message:
          found && found.password === undefined
            ? 'Tài khoản này tạo bằng Google, không có mật khẩu riêng. Hãy dùng nút “Tiếp tục với Google”.'
            : 'Kiểm tra lại số điện thoại / tên đăng nhập và mật khẩu.',
      }
    },
    async register(form) {
      const errors = validateRegister(form, state.accounts)
      if (Object.keys(errors).length > 0) return { ok: false, errors }
      await sleep(FAKE_DELAY_MS)
      dispatch({ type: 'register', phone: form.phone, username: form.username.trim(), password: form.password })
      return { ok: true }
    },
    async google(email, create) {
      const exists = state.accounts.some((a) => a.googleEmail?.toLowerCase() === email.trim().toLowerCase())
      if (!exists && !create) return 'not-found'
      await sleep(FAKE_DELAY_MS)
      dispatch({ type: 'googleSignIn', email, create })
      return 'ok'
    },
    // Bản bấm thử không gửi tin nhắn thật: mã 6 số nào cũng được chấp nhận ở bước sau.
    forgot: () => Promise.resolve({ ok: true }),
    verifyCode: () => Promise.resolve({ ok: true }),
    async resetPassword(id, _token, password) {
      await sleep(FAKE_DELAY_MS)
      // Với tên không có tài khoản vẫn báo thành công để không lộ ai có tài khoản; chỉ là không có gì được đổi.
      const account = findAccount(state.accounts, id)
      if (account) dispatch({ type: 'resetPassword', username: account.username, password })
      return { ok: true }
    },
  }
}

function messageOf(error: unknown): string {
  return error instanceof ApiError ? error.message : 'Không thực hiện được. Hãy thử lại.'
}

/** Máy chủ đòi (hoặc từ chối) mã xác thực hai bước: trả bước tương ứng, không thì undefined. */
export function totpStepOf(error: unknown): TotpStep | undefined {
  if (!(error instanceof ApiError)) return undefined
  return error.code === 'totp_required' ? 'required' : error.code === 'totp_wrong' ? 'wrong' : undefined
}

function remoteAuth(remote: Remote): AuthApi {
  return {
    async login(id, password, totpCode) {
      try {
        await api<TokenReply>('POST', '/auth/login', { body: { id, password, ...(totpCode ? { totpCode } : {}) } })
        await remote.signIn()
        return { ok: true }
      } catch (error) {
        const totp = totpStepOf(error)
        if (totp) return { ok: false, totp, message: messageOf(error) }
        if (error instanceof ApiError && error.status === 401) {
          return { ok: false, message: 'Kiểm tra lại số điện thoại / tên đăng nhập và mật khẩu.' }
        }
        return { ok: false, title: 'Chưa đăng nhập được.', message: messageOf(error) }
      }
    },
    async register(form) {
      try {
        await api<TokenReply>('POST', '/auth/register', {
          body: { phone: form.phone, username: form.username.trim(), password: form.password },
        })
        await remote.signIn()
        return { ok: true }
      } catch (error) {
        const message = messageOf(error)
        if (error instanceof ApiError && error.status === 409) {
          // Máy chủ nói rõ trùng ô nào: đưa lỗi đúng vào ô đó.
          return { ok: false, errors: message.includes('Số điện thoại') ? { phone: message } : { username: message } }
        }
        return { ok: false, failure: message }
      }
    },
    async google(email, create, totpCode) {
      try {
        await api<TokenReply>('POST', '/auth/google', { body: { email, create, ...(totpCode ? { totpCode } : {}) } })
        await remote.signIn()
        return 'ok'
      } catch (error) {
        if (error instanceof ApiError && error.status === 404) return 'not-found'
        return { error: messageOf(error), totp: totpStepOf(error) }
      }
    },
    async forgot(id) {
      try {
        const reply = await api<{ devCode?: string }>('POST', '/auth/password/forgot', { body: { id } })
        // devCode chỉ có khi máy chủ chạy chế độ phát triển (chưa nối cổng SMS); bản chạy thật không bao giờ trả mã về.
        return { ok: true, ...(reply.devCode ? { devCode: reply.devCode } : {}) }
      } catch (error) {
        return { ok: false, message: messageOf(error) }
      }
    },
    async verifyCode(id, code) {
      try {
        const reply = await api<{ resetToken: string }>('POST', '/auth/password/verify', { body: { id, code } })
        return { ok: true, resetToken: reply.resetToken }
      } catch (error) {
        return { ok: false, message: messageOf(error) }
      }
    },
    async resetPassword(_id, resetToken, password) {
      try {
        await api('POST', '/auth/password/reset', { body: { resetToken, password } })
        return { ok: true }
      } catch (error) {
        return { ok: false, message: messageOf(error) }
      }
    },
  }
}

export function useAuthApi(): AuthApi {
  const store = useStore()
  const remote = useRemote()
  return useMemo(() => (IS_REMOTE && remote ? remoteAuth(remote) : localAuth(store)), [store, remote])
}
