import { useTranslation } from 'react-i18next'
import { Outlet } from 'react-router'
import NavBar from './NavBar'

export default function Layout() {
  const { t } = useTranslation()
  return (
    <div className="app-shell">
      <NavBar />
      <main className="app-main container py-4 py-lg-5">
        <Outlet />
      </main>
      <footer className="app-footer py-3">
        <div className="container d-flex flex-wrap justify-content-between gap-2">
          <span>{t('app.name')}</span>
          <span>{t('app.tagline')}</span>
        </div>
      </footer>
    </div>
  )
}
