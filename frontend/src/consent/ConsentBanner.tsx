import { useTranslation } from 'react-i18next'
import { Link } from 'react-router'
import { useConsent } from './ConsentContext'

/** Cookie-/Consent-Banner am unteren Rand; beide Optionen gleichwertig (keine vorausgewählte Zustimmung). */
export default function ConsentBanner() {
  const { t } = useTranslation()
  const { bannerOpen, youtube, setYoutube } = useConsent()
  if (!bannerOpen) return null

  return (
    <section className="consent-banner" role="dialog" aria-labelledby="consent-title" aria-describedby="consent-text">
      <div className="container">
        <div className="consent-banner__box">
          <h2 id="consent-title" className="h6 mb-2">{t('consent.title')}</h2>
          <p id="consent-text" className="small mb-2">{t('consent.text')}</p>
          <p className="small mb-3 text-body-secondary">{t('consent.details')}</p>
          <div className="d-flex flex-wrap gap-2 align-items-center">
            <button type="button" className="btn btn-primary" onClick={() => setYoutube(true)}>
              {t('consent.acceptAll')}
            </button>
            <button type="button" className="btn btn-primary" onClick={() => setYoutube(false)}>
              {t('consent.necessaryOnly')}
            </button>
            {youtube && <span className="small text-body-secondary ms-sm-2">{t('consent.currentlyAllowed')}</span>}
          </div>
          {/* Das Banner verdeckt den Seitenfuß; die Rechtstexte müssen trotzdem erreichbar sein */}
          <div className="d-flex flex-wrap gap-3 small mt-3">
            <Link to="/impressum">{t('pages.imprint')}</Link>
            <Link to="/datenschutz">{t('pages.privacy')}</Link>
          </div>
        </div>
      </div>
    </section>
  )
}
