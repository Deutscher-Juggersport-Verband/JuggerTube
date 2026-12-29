import { useEffect, useMemo, useState } from 'react'
import { useTranslation } from 'react-i18next'
import { Link, useSearchParams } from 'react-router'
import { ApiError } from '../api/client'
import { entitiesApi } from '../api/entities'
import type { Entity, EntityKind, Page, Tournament, Video } from '../api/types'
import { videosApi } from '../api/videos'
import { ErrorAlert } from '../components/forms'
import Loading from '../components/Loading'
import Pagination from '../components/Pagination'
import SearchableSelect from '../components/SearchableSelect'
import type { Option } from '../components/SearchableSelect'
import VideoCard from '../components/VideoCard'
import { entityLabel } from '../entities'
import { useFormat } from '../i18n/format'
import { CATEGORIES } from '../videoRules'

export const SORTS = ['created_desc', 'name_asc', 'name_desc', 'recorded_desc', 'recorded_asc', 'uploaded_desc'] as const
const TEXT_FILTERS = ['name'] as const
/** Auswahl-Filter: URL-Parameter -> Liste, aus der gewählt wird */
const SELECT_FILTERS = [
  { param: 'team_id', kind: 'teams', label: 'team' },
  { param: 'tournament_id', kind: 'tournaments', label: 'tournament' },
] as const
/** team und tournament (Teilstring) versteht die API weiterhin, z. B. aus älteren Links */
const FILTER_PARAMS = [...TEXT_FILTERS, 'team_id', 'tournament_id', 'category', 'channel_id', 'team', 'tournament']

/** Startseite: Videoliste mit Suche, Filter, Sortierung, Paginierung; Zustand in der URL */
export default function HomePage() {
  const { t } = useTranslation()
  const format = useFormat()
  const [params, setParams] = useSearchParams()
  const [data, setData] = useState<Page<Video> | null>(null)
  const [error, setError] = useState<ApiError | null>(null)
  const [entities, setEntities] = useState<Record<EntityKind, Entity[]>>({ channels: [], teams: [], tournaments: [] })
  const [text, setText] = useState(() => Object.fromEntries(TEXT_FILTERS.map((f) => [f, params.get(f) ?? ''])))

  const query = params.toString()
  useEffect(() => {
    setError(null)
    videosApi.list(new URLSearchParams(query)).then(setData).catch((e) => e instanceof ApiError && setError(e))
  }, [query])
  useEffect(() => {
    for (const kind of ['channels', 'teams', 'tournaments'] as const) {
      entitiesApi.options(kind)
        .then((items) => setEntities((current) => ({ ...current, [kind]: items })))
        .catch(() => undefined)
    }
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

  const options = useMemo(() => {
    const toOptions = (kind: EntityKind): Option[] => entities[kind].map((e) => ({
      value: e.id,
      label: entityLabel(kind, e, format.date),
      keywords: (e as Tournament).aliases,
    }))
    return { channels: toOptions('channels'), teams: toOptions('teams'), tournaments: toOptions('tournaments') }
  }, [entities, format.date])
  const selected = (param: string) => (params.get(param) ? Number(params.get(param)) : null)
  const hasFilters = FILTER_PARAMS.some((f) => params.get(f))

  return (
    <>
      <h1 className="visually-hidden">{t('pages.home')}</h1>
      <p className="initiative-note">
        {t('home.initiative')} <Link to="/ueber-uns">{t('home.moreAbout')}</Link>
      </p>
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
          {SELECT_FILTERS.map(({ param, kind, label }) => (
            <div className="col-6 col-lg-3 searchable-filter" key={param}>
              <SearchableSelect id={`filter-${label}`} label={t(`home.filter.${label}`)} options={options[kind]}
                value={selected(param)}
                onChange={(value) => update({ ...text, [label]: null, [param]: value ? String(value) : null })} />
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
            <SearchableSelect id="filter-channel" label={t('home.filter.channel')} options={options.channels}
              value={selected('channel_id')}
              onChange={(value) => update({ ...text, channel_id: value ? String(value) : null })} />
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
