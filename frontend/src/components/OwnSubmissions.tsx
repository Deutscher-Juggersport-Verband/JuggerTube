import { useEffect, useState } from 'react'
import { useTranslation } from 'react-i18next'
import type { Page, Video, VideoStatus } from '../api/types'
import { videosApi } from '../api/videos'
import { useFormat } from '../i18n/format'
import Loading from './Loading'
import Pagination, { usePageParam } from './Pagination'

const BADGE: Record<VideoStatus, string> = {
  pending: 'text-bg-warning',
  approved: 'text-bg-success',
  declined: 'text-bg-secondary',
}

/** Eigene eingereichte Videos mit Status (Kontoseite) */
export default function OwnSubmissions() {
  const { t } = useTranslation()
  const format = useFormat()
  const page = usePageParam()
  const [data, setData] = useState<Page<Video> | null>(null)

  useEffect(() => {
    videosApi.own(page).then(setData).catch(() => setData(null))
  }, [page])

  if (!data) return <Loading />
  if (data.items.length === 0) return <p className="text-body-secondary">{t('account.noSubmissions')}</p>
  return (
    <>
      <div className="table-responsive">
        <table className="table align-middle">
          <thead>
            <tr>
              <th>{t('videoFields.name')}</th>
              <th>{t('videoFields.category')}</th>
              <th>{t('videoFields.upload_date')}</th>
              <th>{t('review.status')}</th>
            </tr>
          </thead>
          <tbody>
            {data.items.map((video) => (
              <tr key={video.id}>
                <td><a href={video.video_link} target="_blank" rel="noreferrer">{video.name}</a></td>
                <td>{t(`enums.category.${video.category}`)}</td>
                <td>{format.date(video.upload_date)}</td>
                <td>
                  {video.status && (
                    <span className={`badge ${BADGE[video.status]}`}>{t(`enums.status.${video.status}`)}</span>
                  )}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      <Pagination page={data.page} pages={data.pages} />
    </>
  )
}
