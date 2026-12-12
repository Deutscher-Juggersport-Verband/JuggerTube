import { Fragment, useEffect, useState } from 'react'
import type { ReactNode } from 'react'
import { useTranslation } from 'react-i18next'
import { Link, useLocation, useParams } from 'react-router'
import { ApiError } from '../api/client'
import type { Video } from '../api/types'
import { videosApi } from '../api/videos'
import { hasRole, useAuth } from '../auth/AuthContext'
import Loading from '../components/Loading'
import { useFormat } from '../i18n/format'
import { youtubeEmbed, youtubeId } from '../youtube'
import NotFoundPage from './NotFoundPage'

/** Videodetailseite: alle Felder; interne Felder nur für MODERATOR/ADMIN (seiten.md) */
export default function VideoDetailPage() {
  const { t } = useTranslation()
  const format = useFormat()
  const { id } = useParams()
  const location = useLocation()
  const { user } = useAuth()
  const [video, setVideo] = useState<Video | null>(null)
  const [missing, setMissing] = useState(false)

  useEffect(() => {
    setVideo(null)
    setMissing(false)
    videosApi.get(Number(id)).then(setVideo).catch((e) => e instanceof ApiError && setMissing(true))
  }, [id])

  if (missing) return <NotFoundPage />
  if (!video) return <Loading />

  const ytId = youtubeId(video.video_link)
  const rows: [string, ReactNode][] = [
    ['category', t(`enums.category.${video.category}`)],
    ['channel_id', <a href={video.channel.channel_link} target="_blank" rel="noreferrer">{video.channel.name}</a>],
    ['tournament_id', video.tournament && (
      video.tournament.jtr_link
        ? <a href={video.tournament.jtr_link} target="_blank" rel="noreferrer">{video.tournament.name}</a>
        : video.tournament.name
    )],
    ['team_one_id', video.team_one?.name],
    ['team_two_id', video.team_two?.name],
    ['game_system', video.game_system && t(`enums.gameSystem.${video.game_system}`)],
    ['weapon_type', video.weapon_type && t(`enums.weaponType.${video.weapon_type}`)],
    ['topic', video.topic],
    ['date_of_recording', format.date(video.date_of_recording)],
    ['upload_date', format.date(video.upload_date)],
    ['guests', video.guests],
    ['comment', video.comment],
  ]
  const internal = hasRole(user, 'moderator') && video.status

  return (
    <article>
      <div className="page-header align-items-start">
        <h1>{video.name}</h1>
        {hasRole(user, 'moderator') && (
          <Link to={`/videos/${video.id}/edit`} state={{ from: location.pathname }}
            className="btn btn-outline-primary text-nowrap">
            {t('entities.edit')}
          </Link>
        )}
      </div>
      {ytId ? (
        <div className="ratio ratio-16x9 mb-3 video-player">
          <iframe src={youtubeEmbed(ytId)} title={video.name} allowFullScreen
            allow="accelerometer; encrypted-media; gyroscope; picture-in-picture" />
        </div>
      ) : null}
      <p className="mb-4">
        <a href={video.video_link} target="_blank" rel="noreferrer" className={ytId ? '' : 'btn btn-primary'}>
          {t(ytId ? 'detail.openOnYoutube' : 'detail.openVideo')}
        </a>
      </p>
      <div className="row g-4">
        <div className="col-lg-8">
          <div className="card">
          <dl className="row card-body mx-0 detail-list">
            {rows.filter(([, value]) => value).map(([field, value]) => (
              <Fragment key={field}>
                <dt className="col-sm-4">{t(`videoFields.${field}`)}</dt>
                <dd className="col-sm-8 text-break" style={{ whiteSpace: 'pre-line' }}>{value}</dd>
              </Fragment>
            ))}
          </dl>
          </div>
        </div>
        {internal && (
          <aside className="col-lg-4">
            <div className="card">
              <div className="card-header">{t('detail.internal')}</div>
              <dl className="card-body mb-0 small">
                <dt>{t('review.status')}</dt>
                <dd>{t(`enums.status.${video.status}`)}</dd>
                <dt>{t('review.uploader')}</dt>
                <dd>{video.uploader?.username ?? t('review.anonymous')}</dd>
                <dt>{t('detail.reviewedBy')}</dt>
                <dd>{video.reviewed_by ? `${video.reviewed_by.username}, ${format.dateTime(video.reviewed_at)}` : '–'}</dd>
                <dt>{t('detail.createdAt')}</dt>
                <dd className="mb-0">{format.dateTime(video.created_at)}</dd>
              </dl>
            </div>
          </aside>
        )}
      </div>
    </article>
  )
}
