import { useTranslation } from 'react-i18next'
import type { ApiKey } from '../api/apiKeys'
import { useFormat } from '../i18n/format'

interface Props {
  keys: ApiKey[]
  /** nur ADMIN: Schalter für auto_approve */
  onToggleAutoApprove?: (key: ApiKey, value: boolean) => void
  /** nur eigene Keys: widerrufen */
  onRevoke?: (key: ApiKey) => void
}

/** Liste von API-Keys (Kontoseite und Nutzerverwaltung) */
export default function ApiKeysTable({ keys, onToggleAutoApprove, onRevoke }: Props) {
  const { t } = useTranslation()
  const format = useFormat()
  if (keys.length === 0) return <p className="text-body-secondary">{t('apiKeys.empty')}</p>

  return (
    <div className="table-responsive">
      <table className="table align-middle mb-0">
        <thead>
          <tr>
            <th>{t('apiKeys.name')}</th>
            <th>{t('apiKeys.created')}</th>
            <th>{t('apiKeys.lastUsed')}</th>
            <th>{t('review.status')}</th>
            <th>{t('apiKeys.autoApprove')}</th>
            {onRevoke && <th><span className="visually-hidden">{t('entities.actions')}</span></th>}
          </tr>
        </thead>
        <tbody>
          {keys.map((key) => {
            const revoked = key.revoked_at !== null
            return (
              <tr key={key.id} className={revoked ? 'text-body-secondary' : undefined}>
                <td>{key.name}</td>
                <td className="text-nowrap">{format.dateTime(key.created_at)}</td>
                <td className="text-nowrap">{key.last_used_at ? format.dateTime(key.last_used_at) : t('apiKeys.never')}</td>
                <td>
                  {revoked ? (
                    <span className="badge text-bg-secondary" title={format.dateTime(key.revoked_at)}>{t('apiKeys.revoked')}</span>
                  ) : (
                    <span className="badge text-bg-success">{t('apiKeys.active')}</span>
                  )}
                </td>
                <td>
                  {onToggleAutoApprove ? (
                    <div className="form-check form-switch mb-0">
                      <input className="form-check-input" type="checkbox" role="switch"
                        aria-label={t('apiKeys.autoApproveFor', { name: key.name })}
                        checked={key.auto_approve} disabled={revoked}
                        onChange={(e) => onToggleAutoApprove(key, e.target.checked)} />
                    </div>
                  ) : (
                    t(key.auto_approve ? 'apiKeys.yes' : 'apiKeys.no')
                  )}
                </td>
                {onRevoke && (
                  <td className="text-end">
                    {!revoked && (
                      <button type="button" className="btn btn-sm btn-outline-danger" onClick={() => onRevoke(key)}>
                        {t('apiKeys.revoke')}
                      </button>
                    )}
                  </td>
                )}
              </tr>
            )
          })}
        </tbody>
      </table>
    </div>
  )
}
