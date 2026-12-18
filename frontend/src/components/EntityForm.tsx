import { useState } from 'react'
import { useTranslation } from 'react-i18next'
import { entitiesApi } from '../api/entities'
import type { Entity, EntityKind } from '../api/types'
import { ENTITY_CONFIG } from '../entities'
import type { ApiErrorItem } from '../api/client'
import { errorText } from '../i18n'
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
      fields.map((f) => {
        const value = (entity as unknown as Record<string, unknown>)?.[f.name]
        if (f.type === 'switch') return [f.name, value ? 'true' : '']
        return [f.name, Array.isArray(value) ? value.join('\n') : String(value ?? '')]
      }),
    ),
  )

  const { busy, error, onSubmit, fieldErrors } = useSubmit(async () => {
    const data = Object.fromEntries(
      fields.map((f) => [
        f.name,
        f.type === 'lines'
          ? values[f.name].split('\n').map((line) => line.trim()).filter(Boolean)
          : f.type === 'switch' ? values[f.name] === 'true' : values[f.name] || null,
      ]),
    )
    const saved = entity
      ? await entitiesApi.update(kind, entity.id, data)
      : await entitiesApi.create(kind, data)
    onSaved(saved)
  })

  return (
    <form onSubmit={(e) => { e.stopPropagation(); void onSubmit(e) }} noValidate>
      <ErrorAlert error={error} />
      {fields.map((field, index) => field.type === 'switch' ? (
        <SwitchField
          key={field.name}
          id={`${idPrefix}-${kind}-${field.name}`}
          name={field.name}
          label={t(`entityFields.${kind}.${field.name}`)}
          hint={t(`entityHints.${field.name}`)}
          checked={values[field.name] === 'true'}
          onChange={(checked) => setValues({ ...values, [field.name]: checked ? 'true' : '' })}
          error={fieldErrors[field.name]}
        />
      ) : field.type === 'lines' ? (
        <LinesField
          key={field.name}
          id={`${idPrefix}-${kind}-${field.name}`}
          name={field.name}
          label={t(`entityFields.${kind}.${field.name}`)}
          hint={t(`entityHints.${field.name}`)}
          value={values[field.name]}
          onChange={(value) => setValues({ ...values, [field.name]: value })}
          error={lineError(fieldErrors, field.name)}
        />
      ) : (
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

/** Fehler zu einer Zeile (Feld "aliases.2") als Fehler des ganzen Felds, mit Zeilennummer */
function lineError(errors: Record<string, ApiErrorItem>, name: string): { item: ApiErrorItem; line?: number } | undefined {
  if (errors[name]) return { item: errors[name] }
  const key = Object.keys(errors).find((k) => k.startsWith(`${name}.`))
  return key ? { item: errors[key], line: Number(key.split('.')[1]) + 1 } : undefined
}

interface SwitchFieldProps {
  id: string
  name: string
  label: string
  hint: string
  checked: boolean
  onChange: (checked: boolean) => void
  error?: ApiErrorItem
}

function SwitchField({ id, name, label, hint, checked, onChange, error }: SwitchFieldProps) {
  const { i18n } = useTranslation()
  return (
    <div className="mb-3">
      <div className="form-check form-switch">
        <input id={id} name={name} type="checkbox" role="switch" checked={checked}
          onChange={(e) => onChange(e.target.checked)} aria-describedby={`${id}-hint`}
          aria-invalid={error ? true : undefined}
          className={`form-check-input ${error ? 'is-invalid' : ''}`} />
        <label htmlFor={id} className="form-check-label">{label}</label>
        {error && <div className="invalid-feedback">{errorText(i18n, error)}</div>}
      </div>
      <div id={`${id}-hint`} className="form-text">{hint}</div>
    </div>
  )
}

interface LinesFieldProps {
  id: string
  name: string
  label: string
  hint: string
  value: string
  onChange: (value: string) => void
  error?: { item: ApiErrorItem; line?: number }
}

function LinesField({ id, name, label, hint, value, onChange, error }: LinesFieldProps) {
  const { t, i18n } = useTranslation()
  return (
    <div className="mb-3">
      <label htmlFor={id} className="form-label">{label}</label>
      <textarea id={id} name={name} rows={3} value={value} onChange={(e) => onChange(e.target.value)}
        className={`form-control ${error ? 'is-invalid' : ''}`} aria-describedby={`${id}-hint`} />
      {error && (
        <div className="invalid-feedback">
          {error.line ? `${t('entityForm.line', { line: error.line })}: ` : ''}
          {errorText(i18n, { ...error.item, field: name })}
        </div>
      )}
      <div id={`${id}-hint`} className="form-text">{hint}</div>
    </div>
  )
}
