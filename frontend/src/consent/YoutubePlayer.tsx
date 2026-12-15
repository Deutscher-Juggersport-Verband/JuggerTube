import { useState } from 'react'
import { useTranslation } from 'react-i18next'
import { youtubeEmbed } from '../youtube'
import { useConsent } from './ConsentContext'

/** YouTube-Player mit Zwei-Klick-Lösung: ohne Einwilligung wird nichts von YouTube geladen. */
export default function YoutubePlayer({ id, title }: { id: string; title: string }) {
  const { t } = useTranslation()
  const { youtube, setYoutube } = useConsent()
  const [loadOnce, setLoadOnce] = useState(false)

  return (
    <div className="ratio ratio-16x9 mb-3 video-player">
      {youtube || loadOnce ? (
        <iframe src={youtubeEmbed(id)} title={title} allowFullScreen
          allow="accelerometer; encrypted-media; gyroscope; picture-in-picture" />
      ) : (
        <div className="video-consent">
          <div className="video-consent__inner">
            <p className="mb-3">{t('consent.playerText')}</p>
            <div className="d-flex flex-wrap justify-content-center gap-2">
              <button type="button" className="btn btn-primary" onClick={() => setLoadOnce(true)}>
                {t('consent.loadVideo')}
              </button>
              <button type="button" className="btn btn-outline-light" onClick={() => setYoutube(true)}>
                {t('consent.alwaysLoad')}
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  )
}
