import { useCallback, useEffect, useState } from 'react'
import type { ReactNode } from 'react'
import { useTranslation } from 'react-i18next'
import { useSearchParams } from 'react-router'
import { adminApi, DELETED_KINDS } from '../api/admin'
import type { AdminUser, DeletedKind } from '../api/admin'
import { ApiError } from '../api/client'
import type { Channel, Page, Team, Tournament, Video } from '../api/types'
import Loading from '../components/Loading'
import Pagination, { usePageParam } from '../components/Pagination'
import { errorText } from '../i18n'
import { useFormat } from '../i18n/format'

type Item = { id: number; name?: string; username?: string }

/** Gelöschte Einträge (ADMIN): Tab pro Art, Tab und Seite in der URL; wiederherstellen */
export default function DeletedPage() {
  const { t, i18n } = useTranslation()
  const format = useFormat()
  const [params, setParams] = useSearchParams()
  const page = usePageParam()
  const typeParam = params.get('type') as DeletedKind | null
  const kind: DeletedKind = typeParam && DELETED_KINDS.includes(typeParam) ? typeParam : DELETED_KINDS[0]
  const [data, setData] = useState<Page<Item> | null>(null)
  const [message, setMessage] = useState<{ type: 'success' | 'danger'; text: string } | null>(null)

  const load = useCallback(() => {
    setData(null)
    adminApi.deleted(kind, page).then((d) => setData(d as Page<Item>)).catch(() => setData(null))
  }, [kind, page])
  useEffect(load, [load])

  const label = (item: Item) => item.name ?? item.username ?? ''

  const restore = async (item: Item) => {
    setMessage(null)
    try {
      await adminApi.restore(kind, item.id)
      setMessage({ type: 'success', text: t('admin.deleted.restored', { name: label(item) }) })
      load()
    } catch (e) {
      if (!(e instanceof ApiError)) return
      const taken = e.errors.filter((err) => err.code === 'taken' && err.field)
      const text = taken.length
        ? t('admin.deleted.conflict', {
            name: label(item),
            fields: taken.map((err) => t(`admin.deleted.uniqueFields.${err.field}`)).join(', '),
          })
        : errorText(i18n, e.errors[0])
      setMessage({ type: 'danger', text })
    }
  }

  const COLUMNS: Record<DeletedKind, [string, (item: never) => ReactNode][]> = {
    tournaments: [
      [t('entityFields.tournaments.name'), (x: Tournament) => x.name],
      [t('entityFields.tournaments.city'), (x: Tournament) => x.city],
      [t('entityFields.tournaments.start_date'), (x: Tournament) => format.date(x.start_date)],
    ],
    teams: [
      [t('entityFields.teams.name'), (x: Team) => x.name],
      [t('entityFields.teams.city'), (x: Team) => x.city],
    ],
    channels: [
      [t('entityFields.channels.name'), (x: Channel) => x.name],
      [t('entityFields.channels.channel_link'), (x: Channel) => x.channel_link],
    ],
    videos: [
      [t('videoFields.name'), (x: Video) => <a href={x.video_link} target="_blank" rel="noreferrer">{x.name}</a>],
      [t('videoFields.category'), (x: Video) => t(`enums.category.${x.category}`)],
      [t('review.status'), (x: Video) => (x.status ? t(`enums.status.${x.status}`) : '')],
      [t('videoFields.channel_id'), (x: Video) => x.channel.name],
    ],
    users: [
      [t('fields.username'), (x: AdminUser) => x.username],
      [t('fields.email'), (x: AdminUser) => x.email],
      [t('admin.users.role'), (x: AdminUser) => t(`enums.role.${x.role}`)],
    ],
  }
  const columns = COLUMNS[kind] as [string, (item: Item) => ReactNode][]

  return (
    <>
      <h1>{t('pages.deleted')}</h1>
      <ul className="nav nav-tabs mb-3" role="tablist">
        {DELETED_KINDS.map((k) => (
          <li className="nav-item" key={k} role="presentation">
            <button type="button" role="tab" aria-selected={k === kind}
              className={`nav-link ${k === kind ? 'active' : ''}`}
              onClick={() => { setMessage(null); setParams({ type: k }) }}>
              {t(`admin.deleted.tabs.${k}`)}
            </button>
          </li>
        ))}
      </ul>
      {message && (
        <div className={`alert alert-${message.type}`} role={message.type === 'danger' ? 'alert' : 'status'}>
          {message.text}
        </div>
      )}
      {!data ? (
        <Loading />
      ) : data.items.length === 0 ? (
        <p className="empty-state">{t('admin.deleted.empty')}</p>
      ) : (
        <div className="table-responsive table-card">
          <table className="table align-middle">
            <thead>
              <tr>
                {columns.map(([title]) => <th key={title}>{title}</th>)}
                <th><span className="visually-hidden">{t('entities.actions')}</span></th>
              </tr>
            </thead>
            <tbody>
              {data.items.map((item) => (
                <tr key={item.id}>
                  {columns.map(([title, cell]) => <td key={title}>{cell(item)}</td>)}
                  <td className="text-end">
                    <button type="button" className="btn btn-sm btn-outline-success" onClick={() => void restore(item)}>
                      {t('admin.deleted.restore')}
                    </button>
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
