import { useCallback, useEffect, useState } from 'react'
import { useTranslation } from 'react-i18next'
import { Link, useSearchParams } from 'react-router'
import { ApiError } from '../api/client'
import { entitiesApi } from '../api/entities'
import type { Entity, EntityKind, Page } from '../api/types'
import { ErrorAlert } from '../components/forms'
import Loading from '../components/Loading'
import Pagination, { usePageParam } from '../components/Pagination'
import { ENTITY_CONFIG } from '../entities'
import { useFormat } from '../i18n/format'

/** Listenseite für Turniere, Teams oder Kanäle (nur MODERATOR/ADMIN) */
export default function EntityListPage({ kind }: { kind: EntityKind }) {
  const { t } = useTranslation()
  const format = useFormat()
  const page = usePageParam()
  const [data, setData] = useState<Page<Entity> | null>(null)
  const [error, setError] = useState<ApiError | null>(null)
  const { columns, fields } = ENTITY_CONFIG[kind]
  const hasAliases = fields.some((f) => f.name === 'aliases')

  // Suche steht in der URL (?q=…&aliases=0), damit Paginierung und Zurück-Navigation sie behalten
  const [params, setParams] = useSearchParams()
  const q = params.get('q') ?? ''
  const searchAliases = hasAliases && params.get('aliases') !== '0'
  const [text, setText] = useState(q)
  useEffect(() => setText(q), [q])

  const load = useCallback(() => {
    entitiesApi.list(kind, page, { q, aliases: searchAliases })
      .then(setData).catch((e) => e instanceof ApiError && setError(e))
  }, [kind, page, q, searchAliases])
  useEffect(load, [load])

  /** Neue Suche startet wieder bei Seite 1 */
  const search = (term: string, aliases: boolean) => {
    const next = new URLSearchParams()
    if (term.trim()) next.set('q', term.trim())
    if (hasAliases && !aliases) next.set('aliases', '0')
    setParams(next)
  }

  /** Alias, über den ein Eintrag gefunden wurde, wenn der Name selbst nicht passt */
  const matchedAlias = (entity: Entity) => {
    if (!q || !searchAliases) return undefined
    const term = q.toLowerCase()
    if (entity.name.toLowerCase().includes(term)) return undefined
    const aliases = 'aliases' in entity ? entity.aliases ?? [] : []
    return aliases.find((alias) => alias.toLowerCase().includes(term))
  }

  const remove = async (entity: Entity) => {
    if (!window.confirm(t('entities.deleteConfirm', { name: entity.name }))) return
    try {
      await entitiesApi.remove(kind, entity.id)
      load()
    } catch (e) {
      if (e instanceof ApiError) setError(e)
    }
  }

  const cell = (entity: Entity, column: string) => {
    const raw = (entity as unknown as Record<string, unknown>)[column]
    if (typeof raw === 'boolean') return raw ? t('entityList.yes') : <span className="text-body-secondary">–</span>
    const value = raw as string | null
    if (column.endsWith('_date')) return format.date(value)
    if (column.endsWith('_link') && value) {
      return <a href={value} target="_blank" rel="noreferrer">{value}</a>
    }
    return value
  }

  return (
    <>
      <div className="page-header">
        <h1 className="mb-0">{t(`pages.${kind}`)}</h1>
        <Link to={`/${kind}/new`} className="btn btn-primary">{t('entities.new')}</Link>
      </div>
      <form className="card card-body filter-panel mb-4" role="search"
        onSubmit={(e) => { e.preventDefault(); search(text, searchAliases) }}>
        <div className="row g-3 align-items-end">
          <div className="col-12 col-md-6">
            <label htmlFor="entity-search" className="form-label">{t('entities.search.label')}</label>
            <input id="entity-search" type="search" className="form-control" value={text}
              onChange={(e) => setText(e.target.value)} />
          </div>
          {hasAliases && (
            <div className="col-12 col-md-auto">
              <div className="form-check mb-md-2">
                <input id="entity-search-aliases" type="checkbox" className="form-check-input"
                  checked={searchAliases} onChange={(e) => search(text, e.target.checked)} />
                <label htmlFor="entity-search-aliases" className="form-check-label">
                  {t('entities.search.aliases')}
                </label>
              </div>
            </div>
          )}
          <div className="col-12 col-md-auto d-flex gap-2">
            <button type="submit" className="btn btn-primary px-4">{t('home.search')}</button>
            {q && (
              <button type="button" className="btn btn-outline-secondary" onClick={() => search('', true)}>
                {t('entities.search.reset')}
              </button>
            )}
          </div>
        </div>
      </form>
      <ErrorAlert error={error} />
      {!data ? (
        <Loading />
      ) : data.items.length === 0 ? (
        <p className="empty-state">{t(q ? 'entities.search.noResults' : 'entities.empty')}</p>
      ) : (
        <div className="table-responsive table-card">
          <table className="table align-middle">
            <thead>
              <tr>
                {columns.map((c) => <th key={c}>{t(`entityFields.${kind}.${c}`)}</th>)}
                <th><span className="visually-hidden">{t('entities.actions')}</span></th>
              </tr>
            </thead>
            <tbody>
              {data.items.map((entity) => (
                <tr key={entity.id}>
                  {columns.map((c) => (
                    <td key={c}>
                      {cell(entity, c)}
                      {c === 'name' && matchedAlias(entity) && (
                        <div className="small text-body-secondary">
                          {t('entities.search.matchedAlias', { alias: matchedAlias(entity) })}
                        </div>
                      )}
                    </td>
                  ))}
                  <td className="text-end text-nowrap">
                    <Link to={`/${kind}/${entity.id}/edit`} className="btn btn-sm btn-outline-primary me-2">
                      {t('entities.edit')}
                    </Link>
                    <button type="button" className="btn btn-sm btn-outline-danger" onClick={() => void remove(entity)}>
                      {t('entities.delete')}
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
