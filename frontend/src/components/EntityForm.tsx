import { useState } from 'react'
import { useTranslation } from 'react-i18next'
import { entitiesApi } from '../api/entities'
import type { Entity, EntityKind } from '../api/types'
import { ENTITY_CONFIG } from '../entities'
import { ErrorAlert, Field, SubmitButton } from './forms'
import { useSubmit } from './useSubmit'

interface Props {
  kind: EntityKind
  entity?: Entity
  onSaved: (entity: Entity) => void
  idPrefix?: string
}

/** Formular für Turnier, Team oder Kanal (Seite und Dialog „Neu anlegen“) */
export default function EntityForm({ kind, entity, onSaved, idPrefix = 'field' }: Props) {
  const { t } = useTranslation()
  const { fields } = ENTITY_CONFIG[kind]
  const [values, setValues] = useState<Record<string, string>>(() =>
    Object.fromEntries(
      fields.map((f) => [f.name, String((entity as unknown as Record<string, unknown>)?.[f.name] ?? '')]),
    ),
  )

  const { busy, error, onSubmit, fieldErrors } = useSubmit(async () => {
    const data = Object.fromEntries(fields.map((f) => [f.name, values[f.name] || null]))
    const saved = entity
      ? await entitiesApi.update(kind, entity.id, data)
      : await entitiesApi.create(kind, data)
    onSaved(saved)
  })

  return (
    <form onSubmit={(e) => { e.stopPropagation(); void onSubmit(e) }} noValidate>
      <ErrorAlert error={error} />
      {fields.map((field, index) => (
        <Field
          autoFocus={idPrefix === 'dialog' && index === 0}
          key={field.name}
          id={`${idPrefix}-${kind}-${field.name}`}
          name={field.name}
          type={field.type}
          label={t(`entityFields.${kind}.${field.name}`) + (field.required ? ' *' : '')}
          value={values[field.name]}
          onChange={(e) => setValues({ ...values, [field.name]: e.target.value })}
          error={fieldErrors[field.name]}
          required={field.required}
        />
      ))}
      <SubmitButton busy={busy}>{t('common.save')}</SubmitButton>
    </form>
  )
}
