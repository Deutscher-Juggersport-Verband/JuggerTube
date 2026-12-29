import { useTranslation } from 'react-i18next'
import { useLegalScroll } from '../legal/useLegalScroll'

/** „Über uns“: wer hinter der Seite steht, mit Links zu Verband und Jugger Media Kollektiv */
export default function AboutPage() {
  const { t } = useTranslation()
  useLegalScroll()
  return (
    <div className="form-card legal-text">
      <h1>{t('pages.about')}</h1>
      <p>{t('about.intro')}</p>
      <h2>{t('about.association')}</h2>
      <a href="https://juggersportverband.de/" target="_blank" rel="noreferrer">{t('about.associationText')}</a>
      <h2>{t('about.juggerMediaCollective')}</h2>
      <a href="https://www.youtube.com/@JuggerMedia" target="_blank" rel="noreferrer">{t('about.juggerMediaCollectiveYoutubeChannel')}</a>
      <br />
      <a href="https://www.patreon.com/juggermediacollective" target="_blank" rel="noreferrer">{t('about.juggerMediaCollectivePatreon')}</a>
      <h2>{t('about.meTitle')}</h2>
      <p>{t('about.meText')}</p>
    </div>
  )
}
