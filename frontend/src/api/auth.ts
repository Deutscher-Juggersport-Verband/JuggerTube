import { request } from './client'

export type Role = 'user' | 'moderator' | 'admin'
export type Language = 'de' | 'en'

export interface User {
  id: number
  username: string
  email: string
  pending_email: string | null
  name: string | null
  picture_url: string | null
  role: Role
  language: Language
}

interface UserResponse {
  user: User
}

export const authApi = {
  me: () => request<{ user: User | null }>('GET', '/auth/me').then((r) => r.user),
  login: (login: string, password: string) =>
    request<UserResponse>('POST', '/auth/login', { login, password }).then((r) => r.user),
  logout: () => request<null>('POST', '/auth/logout'),
  register: (data: {
    username: string
    email: string
    password: string
    password_confirm: string
    language: Language
  }) => request<unknown>('POST', '/auth/register', data),
  verifyEmail: (token: string) => request<unknown>('POST', '/auth/verify-email', { token }),
  resendVerification: (email: string, language: Language) =>
    request<unknown>('POST', '/auth/resend-verification', { email, language }),
  requestPasswordReset: (email: string, language: Language) =>
    request<unknown>('POST', '/auth/password-reset', { email, language }),
  confirmPasswordReset: (token: string, password: string, password_confirm: string) =>
    request<unknown>('POST', '/auth/password-reset/confirm', { token, password, password_confirm }),
}

export const accountApi = {
  update: (data: { name?: string; username?: string; language?: Language }) =>
    request<UserResponse>('PATCH', '/account', data).then((r) => r.user),
  changeEmail: (email: string, current_password: string) =>
    request<UserResponse>('POST', '/account/email', { email, current_password }).then(
      (r) => r.user,
    ),
  changePassword: (current_password: string, new_password: string, new_password_confirm: string) =>
    request<unknown>('POST', '/account/password', {
      current_password,
      new_password,
      new_password_confirm,
    }),
  delete: (current_password: string) =>
    request<null>('DELETE', '/account', { current_password }),
  uploadPicture: (file: File) => {
    const form = new FormData()
    form.append('picture', file)
    return request<UserResponse>('PUT', '/account/picture', form).then((r) => r.user)
  },
  removePicture: () => request<UserResponse>('DELETE', '/account/picture').then((r) => r.user),
}
