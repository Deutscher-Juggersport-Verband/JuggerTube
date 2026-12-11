import { useEffect, useState } from 'react'
import { useTranslation } from 'react-i18next'
import { useLocation, useNavigate, useParams } from 'react-router'
import { ApiError } from '../api/client'
import type { Video } from '../api/types'
import { videosApi } from '../api/videos'
import { ErrorAlert } from '../components/forms'
import Loading from '../components/Loading'
import VideoForm from '../components/VideoForm'

/** Video bearbeiten und löschen (MODERATOR/ADMIN); zurück zur aufrufenden Liste */
export default function VideoEditPage() {
  const { t } = useTranslation()
  const { id } = useParams()
  const navigate = useNavigate()
  const location = useLocation()
  const from = (location.state as { from?: string } | null)?.from
  const back = from ?? `/videos/${id}`
  const [video, setVideo] = useState<Video | null>(null)
  const [error, setError] = useState<ApiError | null>(null)

  useEffect(() => {
    videosApi.get(Number(id)).then(setVideo).catch((e) => e instanceof ApiError && setError(e))
  }, [id])

  const remove = async () => {
    if (!video || !window.confirm(t('entities.deleteConfirm', { name: video.name }))) return
    try {
      await videosApi.remove(video.id)
      // die Detailseite des gelöschten Videos gibt es nicht mehr
      navigate(from && !from.startsWith('/videos/') ? from : '/')
    } catch (e) {
      if (e instanceof ApiError) setError(e)
    }
  }

  return (
    <div className="row justify-content-center">
      <div className="col-lg-8">
        <div className="d-flex justify-content-between align-items-center mb-3">
          <h1 className="mb-0">{t('pages.videoForm')}</h1>
          {video && (
            <button type="button" className="btn btn-outline-danger" onClick={() => void remove()}>
              {t('entities.delete')}
            </button>
          )}
        </div>
        <ErrorAlert error={error} />
        {video && (
          <p>
            {t('review.status')}: <strong>{t(`enums.status.${video.status}`)}</strong>
          </p>
        )}
        {!video && !error && <Loading />}
        {video && <VideoForm video={video} onSaved={() => navigate(back)} />}
      </div>
    </div>
  )
}
