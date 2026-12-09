import type { ReactNode } from 'react'
import { Navigate, useLocation } from 'react-router'
import type { Role } from '../api/auth'
import Loading from '../components/Loading'
import ForbiddenPage from '../pages/ForbiddenPage'
import { hasRole, useAuth } from './AuthContext'

export type Access = 'all' | 'guest' | Role

/** Nur interne Pfade als Rücksprungziel zulassen */
export function safeNext(next: string | null): string {
  return next && next.startsWith('/') && !next.startsWith('//') ? next : '/'
}

/**
 * Zugriffsschutz nach seiten.md:
 * guest = nur nicht eingeloggt, user = eingeloggt, moderator/admin = Mindestrolle.
 */
export default function RequireRole({ access, children }: { access: Access; children: ReactNode }) {
  const { user, loading } = useAuth()
  const location = useLocation()

  if (access === 'all') return children
  if (loading) return <Loading />

  if (access === 'guest') {
    // Eingeloggt (z. B. direkt nach dem Login): zum Rücksprungziel oder zur Startseite
    const next = new URLSearchParams(location.search).get('next')
    return user ? <Navigate to={safeNext(next)} replace /> : children
  }
  if (!user) {
    const next = encodeURIComponent(location.pathname + location.search)
    return <Navigate to={`/login?next=${next}`} replace />
  }
  return hasRole(user, access) ? children : <ForbiddenPage />
}
