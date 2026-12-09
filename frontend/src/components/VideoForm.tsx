import { useCallback, useEffect, useMemo, useState } from 'react'
import { useTranslation } from 'react-i18next'
import { entitiesApi } from '../api/entities'
import type { Channel, Entity, EntityKind, Team, Tournament, Video, VideoCategory } from '../api/types'
import { videosApi } from '../api/videos'
import { hasRole, useAuth } from '../auth/AuthContext'
import { entityLabel } from '../entities'
import { errorText } from '../i18n'
import { useFormat } from '../i18n/format'
import { CATEGORIES, GAME_SYSTEMS, WEAPON_TYPES, isRequired, isShown } from '../videoRules'
import type { ConditionalField } from '../videoRules'
import EntityForm from './EntityForm'
import { ErrorAlert, Field, SubmitButton } from './forms'
import Modal from './Modal'
import SearchableSelect from './SearchableSelect'
import type { Option } from './SearchableSelect'
import { useSubmit } from './useSubmit'

type Refs = 'channel_id' | 'tournament_id' | 'team_one_id' | 'team_two_id'
const REF_KIND: Record<Refs, EntityKind> = {
  channel_id: 'channels',
  tournament_id: 'tournaments',
  team_one_id: 'teams',
  team_two_id: 'teams',
}
const TEXT_FIELDS = ['name', 'category', 'video_link', 'upload_date', 'date_of_recording', 'comment',
  'game_system', 'weapon_type', 'topic', 'guests'] as const

function initialValues(video?: Video) {
  const text = Object.fromEntries(
    TEXT_FIELDS.map((f) => [f, (video?.[f as keyof Video] as string | null) ?? '']),
  ) as Record<(typeof TEXT_FIELDS)[number], string>
  const refs: Record<Refs, number | null> = {
    channel_id: video?.channel.id ?? null,
    tournament_id: video?.tournament?.id ?? null,
    team_one_id: video?.team_one?.id ?? null,
    team_two_id: video?.team_two?.id ?? null,
  }
  return { text, refs }
}

interface Props {
  video?: Video
  onSaved: (video: Video) => void
}

/** Video einreichen bzw. bearbeiten; Felder je nach Kategorie (datenmodell.md) */
export default function VideoForm({ video, onSaved }: Props) {
  const { t, i18n } = useTranslation()
  const format = useFormat()
  const { user } = useAuth()
  const canCreateEntries = hasRole(user, 'moderator')
  const [{ text, refs }, setValues] = useState(() => initialValues(video))
  const [options, setOptions] = useState<Record<EntityKind, Entity[]>>({ channels: [], teams: [], tournaments: [] })
  const [dialog, setDialog] = useState<Refs | null>(null)

  const loadOptions = useCallback(async (kind?: EntityKind) => {
    const kinds: EntityKind[] = kind ? [kind] : ['channels', 'teams', 'tournaments']
    const loaded = await Promise.all(kinds.map((k) => entitiesApi.options(k)))
    setOptions((current) => ({ ...current, ...Object.fromEntries(kinds.map((k, i) => [k, loaded[i]])) }))
  }, [])
  useEffect(() => { void loadOptions() }, [loadOptions])

  // Beim Bearbeiten: verknüpfte, inzwischen gelöschte Einträge bleiben auswählbar
  const selectOptions = useMemo(() => {
    const linked: Partial<Record<EntityKind, Entity[]>> = {
      channels: [video?.channel].filter(Boolean) as Channel[],
      tournaments: [video?.tournament].filter(Boolean) as Tournament[],
      teams: [video?.team_one, video?.team_two].filter(Boolean) as Team[],
    }
    const result = {} as Record<EntityKind, Option[]>
    for (const kind of ['channels', 'teams', 'tournaments'] as EntityKind[]) {
      const all = [...options[kind]]
      for (const entity of linked[kind] ?? []) {
        if (!all.some((e) => e.id === entity.id)) all.push(entity)
      }
      result[kind] = all.map((e) => ({
        value: e.id,
        label: entityLabel(kind, e, format.date) + (e.is_deleted ? ` (${t('videoForm.deleted')})` : ''),
      }))
    }
    return result
  }, [options, video, format.date, t])

  const category = text.category as VideoCategory | ''
  const setText = (field: string, value: string) => setValues((v) => ({ ...v, text: { ...v.text, [field]: value } }))
  const setRef = (field: Refs, value: number | null) => setValues((v) => ({ ...v, refs: { ...v.refs, [field]: value } }))

  const { busy, error, onSubmit, fieldErrors } = useSubmit(async () => {
    const data: Record<string, string | number | null> = {}
    for (const field of TEXT_FIELDS) data[field] = text[field] || null
    Object.assign(data, refs)
    // ausgeblendete Felder nicht mitsenden (das Backend würde sie ohnehin ignorieren)
    for (const field of ['game_system', 'weapon_type', 'topic', 'tournament_id', 'team_one_id', 'team_two_id'] as ConditionalField[]) {
      if (!isShown(category, field)) data[field] = null
    }
    const saved = video ? await videosApi.update(video.id, data) : await videosApi.submit(data)
    if (!video) setValues(initialValues())
    onSaved(saved)
  })
  const fieldError = (field: string) => (fieldErrors[field] ? errorText(i18n, fieldErrors[field]) : undefined)
  const label = (field: string, required = false) => t(`videoFields.${field}`) + (required ? ' *' : '')

  const refSelect = (field: Refs, required: boolean) => (
    <SearchableSelect
      id={`field-${field}`}
      label={t(`videoFields.${field}`)}
      options={selectOptions[REF_KIND[field]]}
      value={refs[field]}
      onChange={(value) => setRef(field, value)}
      required={required}
      error={fieldError(field)}
      hint={canCreateEntries ? undefined : t('videoForm.missingHint')}
      action={
        canCreateEntries && (
          <button type="button" className="btn btn-link btn-sm p-0 mb-2" onClick={() => setDialog(field)}>
            {t('videoForm.createEntry', { kind: t(`entities.kind.${REF_KIND[field]}`) })}
          </button>
        )
      }
    />
  )

  const select = (field: 'category' | 'game_system' | 'weapon_type', values: readonly string[], enumKey: string, required: boolean) => (
    <div className="mb-3">
      <label htmlFor={`field-${field}`} className="form-label">{label(field, required)}</label>
      <select id={`field-${field}`} name={field}
        className={`form-select ${fieldErrors[field] ? 'is-invalid' : ''}`}
        value={text[field]} onChange={(e) => setText(field, e.target.value)}>
        <option value="">{t('videoForm.choose')}</option>
        {values.map((v) => <option key={v} value={v}>{t(`enums.${enumKey}.${v}`)}</option>)}
      </select>
      {fieldErrors[field] && <div className="invalid-feedback">{fieldError(field)}</div>}
    </div>
  )

  return (
    <>
      <form onSubmit={onSubmit} noValidate>
        <ErrorAlert error={error} />
        <Field name="name" label={label('name', true)} value={text.name}
          onChange={(e) => setText('name', e.target.value)} error={fieldErrors.name} />
        {select('category', CATEGORIES, 'category', true)}
        <Field name="video_link" type="url" label={label('video_link', true)} value={text.video_link}
          onChange={(e) => setText('video_link', e.target.value)} error={fieldErrors.video_link} />
        <div className="row">
          <div className="col-sm-6">
            <Field name="upload_date" type="date" label={label('upload_date', true)} value={text.upload_date}
              onChange={(e) => setText('upload_date', e.target.value)} error={fieldErrors.upload_date} />
          </div>
          <div className="col-sm-6">
            <Field name="date_of_recording" type="date" label={label('date_of_recording')}
              value={text.date_of_recording} onChange={(e) => setText('date_of_recording', e.target.value)}
              error={fieldErrors.date_of_recording} />
          </div>
        </div>
        {refSelect('channel_id', true)}

        {isShown(category, 'game_system') && select('game_system', GAME_SYSTEMS, 'gameSystem', true)}
        {isShown(category, 'tournament_id') && refSelect('tournament_id', isRequired(category, 'tournament_id'))}
        {isShown(category, 'team_one_id') && (
          <div className="row">
            <div className="col-sm-6">{refSelect('team_one_id', true)}</div>
            <div className="col-sm-6">{refSelect('team_two_id', true)}</div>
          </div>
        )}
        {isShown(category, 'topic') && (
          <Field name="topic" label={label('topic', true)} value={text.topic}
            onChange={(e) => setText('topic', e.target.value)} error={fieldErrors.topic} />
        )}
        {isShown(category, 'weapon_type') && select('weapon_type', WEAPON_TYPES, 'weaponType', true)}

        {(['comment', 'guests'] as const).map((field) => (
          <div className="mb-3" key={field}>
            <label htmlFor={`field-${field}`} className="form-label">{label(field)}</label>
            <textarea id={`field-${field}`} name={field} rows={3}
              className={`form-control ${fieldErrors[field] ? 'is-invalid' : ''}`}
              value={text[field]} onChange={(e) => setText(field, e.target.value)} />
            {fieldErrors[field] && <div className="invalid-feedback">{fieldError(field)}</div>}
          </div>
        ))}
        <SubmitButton busy={busy}>{video ? t('common.save') : t('videoForm.submit')}</SubmitButton>
      </form>

      {dialog && (
        <Modal title={t('entities.newTitle', { kind: t(`entities.kind.${REF_KIND[dialog]}`) })}
          onClose={() => setDialog(null)}>
          <EntityForm kind={REF_KIND[dialog]} idPrefix="dialog" onSaved={async (entity) => {
            await loadOptions(REF_KIND[dialog])
            setRef(dialog, entity.id)
            setDialog(null)
          }} />
        </Modal>
      )}
    </>
  )
}
