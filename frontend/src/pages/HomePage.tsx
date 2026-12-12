import { useEffect, useMemo, useState } from 'react'
import { useTranslation } from 'react-i18next'
import { useSearchParams } from 'react-router'
import { ApiError } from '../api/client'
import { entitiesApi } from '../api/entities'
import type { Channel, Page, Video } from '../api/types'
import { videosApi } from '../api/videos'
import { ErrorAlert } from '../components/forms'
import Loading from '../components/Loading'
import Pagination from '../components/Pagination'
import SearchableSelect from '../components/SearchableSelect'
import VideoCard from '../components/VideoCard'
import { CATEGORIES } from '../videoRules'

export const SORTS = ['created_desc', 'name_asc', 'name_desc', 'recorded_desc', 'recorded_asc', 'uploaded_desc'] as const
const TEXT_FILTERS = ['name', 'team', 'tournament'] as const

/** Startseite: Videoliste mit Suche, Filter, Sortierung, Paginierung; Zustand in der URL */
export default function HomePage() {
  const { t } = useTranslation()
  const [params, setParams] = useSearchParams()
  const [data, setData] = useState<Page<Video> | null>(null)
  const [error, setError] = useState<ApiError | null>(null)
  const [channels, setChannels] = useState<Channel[]>([])
  const [text, setText] = useState(() => Object.fromEntries(TEXT_FILTERS.map((f) => [f, params.get(f) ?? ''])))

  const query = params.toString()
  useEffect(() => {
    setError(null)
    videosApi.list(new URLSearchParams(query)).then(setData).catch((e) => e instanceof ApiError && setError(e))
  }, [query])
  useEffect(() => {
    entitiesApi.options<Channel>('channels').then(setChannels).catch(() => setChannels([]))
  }, [])
  // Zurück-Button: Textfelder an die URL angleichen
  useEffect(() => {
    const current = new URLSearchParams(query)
    setText(Object.fromEntries(TEXT_FILTERS.map((f) => [f, current.get(f) ?? ''])))
  }, [query])

  /** Filter ändern; jede Änderung startet wieder bei Seite 1 */
  const update = (changes: Record<string, string | null>) => {
    const next = new URLSearchParams(params)
    for (const [key, value] of Object.entries(changes)) {
      if (value) next.set(key, value)
      else next.delete(key)
    }
    next.delete('page')
    setParams(next)
  }

  const channelOptions = useMemo(() => channels.map((c) => ({ value: c.id, label: c.name })), [channels])
  const channelId = params.get('channel_id') ? Number(params.get('channel_id')) : null
  const hasFilters = [...TEXT_FILTERS, 'category', 'channel_id'].some((f) => params.get(f))

  return (
    <>
      <h1 className="visually-hidden">{t('pages.home')}</h1>
      <form
        className="card card-body filter-panel mb-4"
        role="search"
        onSubmit={(e) => { e.preventDefault(); update(text) }}
      >
        <div className="row g-3 align-items-end">
          {TEXT_FILTERS.map((field) => (
            <div className="col-6 col-lg-3" key={field}>
              <label htmlFor={`filter-${field}`} className="form-label">{t(`home.filter.${field}`)}</label>
              <input id={`filter-${field}`} type="search" className="form-control" value={text[field]}
                onChange={(e) => setText({ ...text, [field]: e.target.value })} />
            </div>
          ))}
          <div className="col-6 col-lg-3">
            <label htmlFor="filter-category" className="form-label">{t('home.filter.category')}</label>
            <select id="filter-category" className="form-select" value={params.get('category') ?? ''}
              onChange={(e) => update({ ...text, category: e.target.value })}>
              <option value="">{t('home.filter.all')}</option>
              {CATEGORIES.map((c) => <option key={c} value={c}>{t(`enums.category.${c}`)}</option>)}
            </select>
          </div>
          <div className="col-6 col-lg-3 searchable-filter">
            <SearchableSelect id="filter-channel" label={t('home.filter.channel')} options={channelOptions}
              value={channelId} onChange={(value) => update({ ...text, channel_id: value ? String(value) : null })} />
          </div>
          <div className="col-6 col-lg-3">
            <label htmlFor="sort" className="form-label">{t('home.sort.label')}</label>
            <select id="sort" className="form-select" value={params.get('sort') ?? 'created_desc'}
              onChange={(e) => update({ ...text, sort: e.target.value === 'created_desc' ? null : e.target.value })}>
              {SORTS.map((s) => <option key={s} value={s}>{t(`home.sort.${s}`)}</option>)}
            </select>
          </div>
          <div className="col-12 col-lg-6 d-flex flex-wrap gap-2 justify-content-lg-end">
            <button type="submit" className="btn btn-primary px-4">{t('home.search')}</button>
            {hasFilters && (
              <button type="button" className="btn btn-outline-secondary" onClick={() => {
                setParams(params.get('sort') ? { sort: params.get('sort')! } : {})
              }}>
                {t('home.reset')}
              </button>
            )}
          </div>
        </div>
      </form>

      <ErrorAlert error={error} />
      {!data && !error ? (
        <Loading />
      ) : data && data.items.length === 0 ? (
        <p className="empty-state">{t(hasFilters ? 'home.noResults' : 'home.empty')}</p>
      ) : data && (
        <>
          <p className="result-count">{t('home.count', { count: data.total })}</p>
          <div className="row row-cols-1 row-cols-sm-2 row-cols-lg-3 row-cols-xl-4 g-3 mb-4">
            {data.items.map((video) => <div className="col" key={video.id}><VideoCard video={video} /></div>)}
          </div>
          <Pagination page={data.page} pages={data.pages} />
        </>
      )}
    </>
  )
}
