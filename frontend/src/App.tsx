import { Route, Routes } from 'react-router'
import type { Access } from './auth/RequireRole'
import RequireRole from './auth/RequireRole'
import Layout from './components/Layout'
import AccountPage from './pages/AccountPage'
import LoginPage from './pages/LoginPage'
import NotFoundPage from './pages/NotFoundPage'
import PlaceholderPage from './pages/PlaceholderPage'
import RegisterPage from './pages/RegisterPage'
import ResetPasswordPage from './pages/ResetPasswordPage'
import VerifyEmailPage from './pages/VerifyEmailPage'

/** Alle Seiten aus seiten.md mit Zugriff; Platzhalter werden in späteren Meilensteinen gefüllt. */
export const ROUTES: { path: string; access: Access; element: React.ReactNode }[] = [
  { path: '/', access: 'all', element: <PlaceholderPage titleKey="pages.home" /> },
  { path: '/videos/:id', access: 'all', element: <PlaceholderPage titleKey="pages.videoDetail" /> },
  { path: '/submit', access: 'all', element: <PlaceholderPage titleKey="pages.submitVideo" /> },
  { path: '/videos/:id/edit', access: 'moderator', element: <PlaceholderPage titleKey="pages.videoForm" /> },
  { path: '/pending', access: 'moderator', element: <PlaceholderPage titleKey="pages.pending" /> },
  { path: '/declined', access: 'moderator', element: <PlaceholderPage titleKey="pages.declined" /> },
  { path: '/tournaments', access: 'moderator', element: <PlaceholderPage titleKey="pages.tournaments" /> },
  { path: '/tournaments/new', access: 'moderator', element: <PlaceholderPage titleKey="pages.tournamentForm" /> },
  { path: '/tournaments/:id/edit', access: 'moderator', element: <PlaceholderPage titleKey="pages.tournamentForm" /> },
  { path: '/teams', access: 'moderator', element: <PlaceholderPage titleKey="pages.teams" /> },
  { path: '/teams/new', access: 'moderator', element: <PlaceholderPage titleKey="pages.teamForm" /> },
  { path: '/teams/:id/edit', access: 'moderator', element: <PlaceholderPage titleKey="pages.teamForm" /> },
  { path: '/channels', access: 'moderator', element: <PlaceholderPage titleKey="pages.channels" /> },
  { path: '/channels/new', access: 'moderator', element: <PlaceholderPage titleKey="pages.channelForm" /> },
  { path: '/channels/:id/edit', access: 'moderator', element: <PlaceholderPage titleKey="pages.channelForm" /> },
  { path: '/admin/users', access: 'admin', element: <PlaceholderPage titleKey="pages.users" /> },
  { path: '/admin/deleted', access: 'admin', element: <PlaceholderPage titleKey="pages.deleted" /> },
  { path: '/register', access: 'guest', element: <RegisterPage /> },
  { path: '/login', access: 'guest', element: <LoginPage /> },
  { path: '/reset-password', access: 'guest', element: <ResetPasswordPage /> },
  { path: '/verify-email', access: 'all', element: <VerifyEmailPage /> },
  { path: '/account', access: 'user', element: <AccountPage /> },
]

export default function App() {
  return (
    <Routes>
      <Route element={<Layout />}>
        {ROUTES.map(({ path, access, element }) => (
          <Route key={path} path={path} element={<RequireRole access={access}>{element}</RequireRole>} />
        ))}
        <Route path="*" element={<NotFoundPage />} />
      </Route>
    </Routes>
  )
}
