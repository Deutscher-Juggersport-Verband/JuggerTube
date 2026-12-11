import { useCallback, useEffect, useState } from 'react'
import { useTranslation } from 'react-i18next'
import type { AdminUser } from '../api/admin'
import type { ApiKey } from '../api/apiKeys'
import { apiKeysApi } from '../api/apiKeys'
import { ApiError } from '../api/client'
import ApiKeysTable from './ApiKeysTable'
import { ErrorAlert } from './forms'
import Loading from './Loading'
import Modal from './Modal'

/** Nutzerverwaltung: API-Keys einer Person mit Schalter auto_approve (api.md) */
export default function UserApiKeysDialog({ user, onClose }: { user: AdminUser; onClose: () => void }) {
  const { t } = useTranslation()
  const [keys, setKeys] = useState<ApiKey[] | null>(null)
  const [error, setError] = useState<ApiError | null>(null)

  const load = useCallback(() => {
    apiKeysApi.ofUser(user.id).then(setKeys).catch((e) => e instanceof ApiError && setError(e))
  }, [user.id])
  useEffect(load, [load])

  const toggle = async (key: ApiKey, value: boolean) => {
    setError(null)
    try {
      await apiKeysApi.setAutoApprove(key.id, value)
      load()
    } catch (e) {
      if (e instanceof ApiError) setError(e)
    }
  }

  return (
    <Modal title={t('apiKeys.dialogTitle', { name: user.username })} onClose={onClose}>
      <ErrorAlert error={error} />
      {!keys ? <Loading /> : <ApiKeysTable keys={keys} onToggleAutoApprove={(k, v) => void toggle(k, v)} />}
    </Modal>
  )
}
