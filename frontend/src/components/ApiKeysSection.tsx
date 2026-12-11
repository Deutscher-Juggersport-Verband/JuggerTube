import { useCallback, useEffect, useState } from 'react'
import { useTranslation } from 'react-i18next'
import type { ApiKey } from '../api/apiKeys'
import { API_DOCS_URL, apiKeysApi } from '../api/apiKeys'
import { ApiError } from '../api/client'
import { hasRole, useAuth } from '../auth/AuthContext'
import ApiKeysTable from './ApiKeysTable'
import { ErrorAlert, Field, SubmitButton } from './forms'
import Loading from './Loading'
import { useSubmit } from './useSubmit'

/** Kontoseite: eigene API-Keys erzeugen und widerrufen (MODERATOR/ADMIN); ADMIN zusätzlich auto_approve */
export default function ApiKeysSection() {
  const { t } = useTranslation()
  const { user } = useAuth()
  const [keys, setKeys] = useState<ApiKey[] | null>(null)
  const [name, setName] = useState('')
  const [created, setCreated] = useState<{ name: string; key: string } | null>(null)
  const [copied, setCopied] = useState(false)
  const [actionError, setActionError] = useState<ApiError | null>(null)

  const load = useCallback(() => {
    apiKeysApi.own().then(setKeys).catch((e) => e instanceof ApiError && setActionError(e))
  }, [])
  useEffect(load, [load])

  const { busy, error, onSubmit, fieldErrors } = useSubmit(async () => {
    const result = await apiKeysApi.create(name)
    setCreated({ name: result.item.name, key: result.key })
    setCopied(false)
    setName('')
    load()
  })

  const act = async (action: () => Promise<unknown>) => {
    setActionError(null)
    try {
      await action()
      load()
    } catch (e) {
      if (e instanceof ApiError) setActionError(e)
    }
  }

  const copy = async () => {
    if (!created) return
    await navigator.clipboard?.writeText(created.key)
    setCopied(true)
  }

  return (
    <>
      <p className="text-body-secondary">
        {t('apiKeys.intro')}{' '}
        <a href={API_DOCS_URL} target="_blank" rel="noreferrer">{t('apiKeys.docs')}</a>
      </p>
      {created && (
        <div className="alert alert-warning" role="status">
          <p className="mb-2">{t('apiKeys.createdOnce', { name: created.name })}</p>
          <div className="input-group">
            <input className="form-control font-monospace" readOnly value={created.key}
              aria-label={t('apiKeys.newKey')} onFocus={(e) => e.target.select()} />
            <button type="button" className="btn btn-outline-secondary" onClick={() => void copy()}>
              {copied ? t('apiKeys.copied') : t('apiKeys.copy')}
            </button>
          </div>
        </div>
      )}
      <ErrorAlert error={actionError} />
      <form className="row g-2 align-items-end mb-3" onSubmit={onSubmit} noValidate>
        <ErrorAlert error={error} />
        <div className="col-sm-8 col-md-6">
          <Field name="api_key_name" id="field-api-key-name" label={t('apiKeys.name')} value={name}
            onChange={(e) => setName(e.target.value)} error={fieldErrors.name}
            placeholder={t('apiKeys.nameHint')} />
        </div>
        <div className="col-auto mb-3">
          <SubmitButton busy={busy}>{t('apiKeys.create')}</SubmitButton>
        </div>
      </form>
      {!keys ? (
        <Loading />
      ) : (
        <ApiKeysTable
          keys={keys}
          onRevoke={(key) => {
            if (window.confirm(t('apiKeys.revokeConfirm', { name: key.name }))) void act(() => apiKeysApi.revoke(key.id))
          }}
          onToggleAutoApprove={hasRole(user, 'admin')
            ? (key, value) => void act(() => apiKeysApi.setAutoApprove(key.id, value))
            : undefined}
        />
      )}
    </>
  )
}
