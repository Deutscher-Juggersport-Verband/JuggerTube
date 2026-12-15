import { useTranslation } from 'react-i18next'
import { Link } from 'react-router'
import type { Video } from '../api/types'
import { useConsent } from '../consent/ConsentContext'
import { useFormat } from '../i18n/format'
import { youtubeId, youtubeThumbnail } from '../youtube'

/** Karte auf der Startseite (seiten.md, Darstellung) */
export default function VideoCard({ video }: { video: Video }) {
  const { t } = useTranslation()
  const format = useFormat()
  const { youtube } = useConsent()
  const id = youtubeId(video.video_link)
  const teams = [video.team_one?.name, video.team_two?.name].filter(Boolean).join(' – ')
  const date = video.date_of_recording ?? video.upload_date

  return (
    <div className="card h-100 video-card">
      <Link to={`/videos/${video.id}`} className="ratio ratio-16x9 video-thumb" tabIndex={-1} aria-hidden="true">
        {id && youtube ? (
          <img src={youtubeThumbnail(id)} alt="" loading="lazy" className="card-img-top object-fit-cover" />
        ) : (
          <div className="d-flex align-items-center justify-content-center text-body-secondary">
            {t(id ? 'consent.previewHidden' : 'home.noPreview')}
          </div>
        )}
      </Link>
      <div className="card-body">
        <span className="badge category-badge mb-2">{t(`enums.category.${video.category}`)}</span>
        <h2 className="h6 card-title mb-1">
          <Link to={`/videos/${video.id}`} className="stretched-link text-decoration-none">{video.name}</Link>
        </h2>
        {teams && <div className="small text-body-secondary">{teams}</div>}
        {video.tournament && <div className="small text-body-secondary">{video.tournament.name}</div>}
      </div>
      <div className="card-footer small text-body-secondary d-flex justify-content-between">
        <span className="text-truncate me-2">{video.channel.name}</span>
        <span className="text-nowrap" title={t(video.date_of_recording ? 'videoFields.date_of_recording' : 'videoFields.upload_date')}>
          {format.date(date)}
        </span>
      </div>
    </div>
  )
}
