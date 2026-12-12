import { useEffect, useState } from 'react'
import { useTranslation } from 'react-i18next'
import { Link, useNavigate, useParams } from 'react-router'
import { ApiError } from '../api/client'
import { entitiesApi } from '../api/entities'
import type { Entity, EntityKind } from '../api/types'
import EntityForm from '../components/EntityForm'
import { ErrorAlert } from '../components/forms'
import Loading from '../components/Loading'

/** Turnier, Team oder Kanal anlegen (/kind/new) oder bearbeiten (/kind/:id/edit) */
export default function EntityFormPage({ kind }: { kind: EntityKind }) {
  const { t } = useTranslation()
  const navigate = useNavigate()
  const { id } = useParams()
  const [entity, setEntity] = useState<Entity | null>(null)
  const [error, setError] = useState<ApiError | null>(null)

  useEffect(() => {
    if (!id) return
    entitiesApi.get(kind, Number(id)).then(setEntity).catch((e) => e instanceof ApiError && setError(e))
  }, [kind, id])

  const title = t(id ? 'entities.editTitle' : 'entities.newTitle', { kind: t(`entities.kind.${kind}`) })

  return (
    <div className="row justify-content-center">
      <div className="col-md-8 col-lg-6 form-card">
        <h1>{title}</h1>
        <ErrorAlert error={error} />
        {id && !entity && !error ? (
          <Loading />
        ) : (
          (!id || entity) && (
            <EntityForm kind={kind} entity={entity ?? undefined} onSaved={() => navigate(`/${kind}`)} />
          )
        )}
        <p className="mt-3"><Link to={`/${kind}`}>{t('entities.backToList')}</Link></p>
      </div>
    </div>
  )
}
