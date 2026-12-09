import { createContext, useCallback, useContext, useEffect, useMemo, useState } from 'react'
import type { ReactNode } from 'react'
import { useTranslation } from 'react-i18next'
import { accountApi, authApi } from '../api/auth'
import type { Language, Role, User } from '../api/auth'
import { isLanguage, storeLanguage } from '../i18n/language'

interface AuthState {
  user: User | null
  loading: boolean
  login: (login: string, password: string) => Promise<User>
  logout: () => Promise<void>
  setUser: (user: User | null) => void
  changeLanguage: (language: Language) => Promise<void>
}

const AuthContext = createContext<AuthState | null>(null)

const ROLE_LEVEL: Record<Role, number> = { user: 1, moderator: 2, admin: 3 }

export function hasRole(user: User | null, minimum: Role): boolean {
  return user !== null && ROLE_LEVEL[user.role] >= ROLE_LEVEL[minimum]
}

interface Props {
  children: ReactNode
  /** Für Tests: Startzustand ohne Request an /api/auth/me */
  initialUser?: User | null
}

export function AuthProvider({ children, initialUser }: Props) {
  const { i18n } = useTranslation()
  const [user, setUserState] = useState<User | null>(initialUser ?? null)
  const [loading, setLoading] = useState(initialUser === undefined)

  // Eingeloggt: User.language hat Vorrang vor Browsersprache und gespeicherter Wahl
  const setUser = useCallback(
    (next: User | null) => {
      setUserState(next)
      if (next && isLanguage(next.language) && next.language !== i18n.language) {
        void i18n.changeLanguage(next.language)
      }
    },
    [i18n],
  )

  useEffect(() => {
    if (initialUser !== undefined) return
    authApi
      .me()
      .then(setUser)
      .catch(() => setUser(null))
      .finally(() => setLoading(false))
  }, [initialUser, setUser])

  const login = useCallback(
    async (identifier: string, password: string) => {
      const loggedIn = await authApi.login(identifier, password)
      setUser(loggedIn)
      return loggedIn
    },
    [setUser],
  )

  const logout = useCallback(async () => {
    await authApi.logout()
    setUserState(null)
  }, [])

  const changeLanguage = useCallback(
    async (language: Language) => {
      storeLanguage(language) // gilt auch nach dem Abmelden (Gast)
      await i18n.changeLanguage(language)
      if (user) setUserState(await accountApi.update({ language }))
    },
    [i18n, user],
  )

  const value = useMemo(
    () => ({ user, loading, login, logout, setUser, changeLanguage }),
    [user, loading, login, logout, setUser, changeLanguage],
  )
  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>
}

export function useAuth(): AuthState {
  const context = useContext(AuthContext)
  if (!context) throw new Error('useAuth must be used inside AuthProvider')
  return context
}
