import { useCallback, useEffect, useState } from 'react'
import { useTranslation } from 'react-i18next'
import { Link, useLocation } from 'react-router'
import { ApiError } from '../api/client'
import type { Page, Video } from '../api/types'
import { videosApi } from '../api/videos'
import { ErrorAlert } from '../components/forms'
import Loading from '../components/Loading'
import Pagination, { usePageParam } from '../components/Pagination'
import { useFormat } from '../i18n/format'

/** Pending- bzw. Declined-Übersicht (seiten.md); Declined: nur Freigeben */
export default function ReviewPage({ status }: { status: 'pending' | 'declined' }) {
  const { t } = useTranslation()
  const format = useFormat()
  const location = useLocation()
  const page = usePageParam()
  const [data, setData] = useState<Page<Video> | null>(null)
  const [error, setError] = useState<ApiError | null>(null)

  const load = useCallback(() => {
    videosApi.review(status, page).then(setData).catch((e) => e instanceof ApiError && setError(e))
  }, [status, page])
  useEffect(load, [load])

  const act = async (action: 'approve' | 'decline', video: Video) => {
    setError(null)
    try {
      await videosApi[action](video.id)
      load()
    } catch (e) {
      if (e instanceof ApiError) setError(e)
    }
  }

  return (
    <>
      <h1>{t(`pages.${status}`)}</h1>
      <ErrorAlert error={error} />
      {!data ? (
        <Loading />
      ) : data.items.length === 0 ? (
        <p className="empty-state">{t(`review.empty.${status}`)}</p>
      ) : (
        <div className="table-responsive table-card">
          <table className="table align-middle">
            <thead>
              <tr>
                <th>{t('videoFields.name')}</th>
                <th>{t('videoFields.category')}</th>
                <th>{t('videoFields.channel_id')}</th>
                <th>{t('review.uploader')}</th>
                <th>{t(status === 'pending' ? 'review.submittedAt' : 'review.declinedAt')}</th>
                <th><span className="visually-hidden">{t('entities.actions')}</span></th>
              </tr>
            </thead>
            <tbody>
              {data.items.map((video) => (
                <tr key={video.id}>
                  <td><a href={video.video_link} target="_blank" rel="noreferrer">{video.name}</a></td>
                  <td>{t(`enums.category.${video.category}`)}</td>
                  <td>{video.channel.name}</td>
                  <td>{video.uploader?.username ?? t('review.anonymous')}</td>
                  <td>
                    {status === 'pending'
                      ? format.dateTime(video.created_at)
                      : `${format.dateTime(video.reviewed_at)} (${video.reviewed_by?.username ?? ''})`}
                  </td>
                  <td className="text-end text-nowrap">
                    <button type="button" className="btn btn-sm btn-success me-2" onClick={() => void act('approve', video)}>
                      {t('review.approve')}
                    </button>
                    {status === 'pending' && (
                      <button type="button" className="btn btn-sm btn-outline-danger me-2" onClick={() => void act('decline', video)}>
                        {t('review.decline')}
                      </button>
                    )}
                    <Link to={`/videos/${video.id}/edit`} state={{ from: location.pathname + location.search }}
                      className="btn btn-sm btn-outline-primary">
                      {t('entities.edit')}
                    </Link>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
      {data && <Pagination page={data.page} pages={data.pages} />}
    </>
  )
}
