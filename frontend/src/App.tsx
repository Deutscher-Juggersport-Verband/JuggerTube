import { Route, Routes } from 'react-router'
import type { Access } from './auth/RequireRole'
import RequireRole from './auth/RequireRole'
import Layout from './components/Layout'
import AboutPage from './pages/AboutPage'
import AccountPage from './pages/AccountPage'
import EntityFormPage from './pages/EntityFormPage'
import DeletedPage from './pages/DeletedPage'
import EntityListPage from './pages/EntityListPage'
import ExportPage from './pages/ExportPage'
import ImprintPage from './pages/ImprintPage'
import PrivacyPage from './pages/PrivacyPage'
import UsersPage from './pages/UsersPage'
import HomePage from './pages/HomePage'
import VideoDetailPage from './pages/VideoDetailPage'
import ReviewPage from './pages/ReviewPage'
import SubmitVideoPage from './pages/SubmitVideoPage'
import VideoEditPage from './pages/VideoEditPage'
import LoginPage from './pages/LoginPage'
import NotFoundPage from './pages/NotFoundPage'
import RegisterPage from './pages/RegisterPage'
import ResetPasswordPage from './pages/ResetPasswordPage'
import VerifyEmailPage from './pages/VerifyEmailPage'

/** Alle Seiten aus seiten.md mit Zugriff; Platzhalter werden in späteren Meilensteinen gefüllt. */
export const ROUTES: { path: string; access: Access; element: React.ReactNode }[] = [
  { path: '/', access: 'all', element: <HomePage /> },
  { path: '/videos/:id', access: 'all', element: <VideoDetailPage /> },
  { path: '/submit', access: 'all', element: <SubmitVideoPage /> },
  { path: '/videos/:id/edit', access: 'moderator', element: <VideoEditPage /> },
  { path: '/pending', access: 'moderator', element: <ReviewPage key="pending" status="pending" /> },
  { path: '/declined', access: 'moderator', element: <ReviewPage key="declined" status="declined" /> },
  { path: '/tournaments', access: 'moderator', element: <EntityListPage key="tournaments" kind="tournaments" /> },
  { path: '/tournaments/new', access: 'moderator', element: <EntityFormPage kind="tournaments" /> },
  { path: '/tournaments/:id/edit', access: 'moderator', element: <EntityFormPage kind="tournaments" /> },
  { path: '/teams', access: 'moderator', element: <EntityListPage key="teams" kind="teams" /> },
  { path: '/teams/new', access: 'moderator', element: <EntityFormPage kind="teams" /> },
  { path: '/teams/:id/edit', access: 'moderator', element: <EntityFormPage kind="teams" /> },
  { path: '/channels', access: 'moderator', element: <EntityListPage key="channels" kind="channels" /> },
  { path: '/channels/new', access: 'moderator', element: <EntityFormPage kind="channels" /> },
  { path: '/channels/:id/edit', access: 'moderator', element: <EntityFormPage kind="channels" /> },
  { path: '/admin/users', access: 'admin', element: <UsersPage /> },
  { path: '/admin/deleted', access: 'admin', element: <DeletedPage /> },
  { path: '/admin/export', access: 'admin', element: <ExportPage /> },
  { path: '/register', access: 'guest', element: <RegisterPage /> },
  { path: '/login', access: 'guest', element: <LoginPage /> },
  { path: '/reset-password', access: 'guest', element: <ResetPasswordPage /> },
  { path: '/verify-email', access: 'all', element: <VerifyEmailPage /> },
  { path: '/account', access: 'user', element: <AccountPage /> },
  { path: '/ueber-uns', access: 'all', element: <AboutPage /> },
  { path: '/impressum', access: 'all', element: <ImprintPage /> },
  { path: '/datenschutz', access: 'all', element: <PrivacyPage /> },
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
