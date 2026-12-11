import { useCallback, useEffect, useState } from 'react'
import { useTranslation } from 'react-i18next'
import { Link } from 'react-router'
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
  const { columns } = ENTITY_CONFIG[kind]

  const load = useCallback(() => {
    entitiesApi.list(kind, page).then(setData).catch((e) => e instanceof ApiError && setError(e))
  }, [kind, page])
  useEffect(load, [load])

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
    const value = (entity as unknown as Record<string, string | null>)[column]
    if (column.endsWith('_date')) return format.date(value)
    if (column.endsWith('_link') && value) {
      return <a href={value} target="_blank" rel="noreferrer">{value}</a>
    }
    return value
  }

  return (
    <>
      <div className="d-flex justify-content-between align-items-center mb-3">
        <h1 className="mb-0">{t(`pages.${kind}`)}</h1>
        <Link to={`/${kind}/new`} className="btn btn-primary">{t('entities.new')}</Link>
      </div>
      <ErrorAlert error={error} />
      {!data ? (
        <Loading />
      ) : data.items.length === 0 ? (
        <p className="text-body-secondary">{t('entities.empty')}</p>
      ) : (
        <div className="table-responsive">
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
                  {columns.map((c) => <td key={c}>{cell(entity, c)}</td>)}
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
