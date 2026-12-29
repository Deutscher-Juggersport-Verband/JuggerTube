import { useTranslation } from 'react-i18next'
import { Link, Outlet } from 'react-router'
import ConsentBanner from '../consent/ConsentBanner'
import { useConsent } from '../consent/ConsentContext'
import NavBar from './NavBar'

export default function Layout() {
  const { t } = useTranslation()
  const { openSettings } = useConsent()
  return (
    <div className="app-shell">
      <NavBar />
      <main className="app-main container py-4 py-lg-5">
        <Outlet />
      </main>
      <footer className="app-footer py-3">
        <div className="container d-flex flex-wrap justify-content-between gap-2">
          <span>{t('app.name')}</span>
          <span className="d-flex flex-wrap gap-3">
            <span>{t('app.tagline')}</span>
            <Link className="footer-link" to="/ueber-uns">{t('pages.about')}</Link>
            <Link className="footer-link" to="/impressum">{t('pages.imprint')}</Link>
            <Link className="footer-link" to="/datenschutz">{t('pages.privacy')}</Link>
            <button type="button" className="btn btn-link p-0 footer-link" onClick={openSettings}>
              {t('consent.settings')}
            </button>
          </span>
        </div>
      </footer>
      <ConsentBanner />
    </div>
  )
}
