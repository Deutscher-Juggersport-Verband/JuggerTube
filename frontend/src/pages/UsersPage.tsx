import { useCallback, useEffect, useState } from 'react'
import { useTranslation } from 'react-i18next'
import { useNavigate } from 'react-router'
import type { AdminUser } from '../api/admin'
import { adminApi } from '../api/admin'
import type { Role } from '../api/auth'
import { ApiError } from '../api/client'
import type { Page } from '../api/types'
import { useAuth } from '../auth/AuthContext'
import Loading from '../components/Loading'
import UserApiKeysDialog from '../components/UserApiKeysDialog'
import Pagination, { usePageParam } from '../components/Pagination'
import { errorText } from '../i18n'
import { useFormat } from '../i18n/format'

const ROLES: Role[] = ['user', 'moderator', 'admin']

/** Nutzerverwaltung (ADMIN): Rollen vergeben, Konten löschen; Regeln in rollen-und-rechte.md, Prüfung im Backend */
export default function UsersPage() {
  const { t, i18n } = useTranslation()
  const format = useFormat()
  const navigate = useNavigate()
  const { user: me, setUser } = useAuth()
  const page = usePageParam()
  const [data, setData] = useState<Page<AdminUser> | null>(null)
  const [message, setMessage] = useState<{ type: 'success' | 'danger'; text: string } | null>(null)
  const [keysOf, setKeysOf] = useState<AdminUser | null>(null)

  const load = useCallback(() => {
    adminApi.users(page).then(setData).catch(() => setData(null))
  }, [page])
  useEffect(load, [load])

  const showError = (e: unknown) => {
    if (!(e instanceof ApiError)) return
    const error = e.errors[0]
    const key = `admin.users.errors.${error.code}`
    setMessage({ type: 'danger', text: i18n.exists(key) ? t(key) : errorText(i18n, error) })
    load()
  }

  const changeRole = async (target: AdminUser, role: Role) => {
    if (target.id === me?.id && role !== 'admin' && !window.confirm(t('admin.users.selfConfirm'))) return
    setMessage(null)
    try {
      const updated = await adminApi.setRole(target.id, role)
      if (target.id === me?.id && me) {
        // eigene Rolle abgegeben: kein Zugriff mehr auf diese Seite
        setUser({ ...me, role: updated.role })
        navigate('/')
        return
      }
      setMessage({ type: 'success', text: t('admin.users.changed', { name: updated.username, role: t(`enums.role.${role}`) }) })
      load()
    } catch (e) {
      showError(e)
    }
  }

  const deleteUser = async (target: AdminUser) => {
    if (!window.confirm(t('admin.users.deleteConfirm', { name: target.username }))) return
    setMessage(null)
    try {
      await adminApi.deleteUser(target.id)
      setMessage({ type: 'success', text: t('admin.users.deleted', { name: target.username }) })
      load()
    } catch (e) {
      showError(e)
    }
  }

  return (
    <>
      <h1>{t('pages.users')}</h1>
      {message && (
        <div className={`alert alert-${message.type}`} role={message.type === 'danger' ? 'alert' : 'status'}>
          {message.text}
        </div>
      )}
      {!data ? (
        <Loading />
      ) : (
        <div className="table-responsive table-card">
          <table className="table align-middle users-table">
            <thead>
              <tr>
                <th>{t('fields.username')}</th>
                <th>{t('fields.email')}</th>
                <th>{t('fields.name')}</th>
                <th>{t('admin.users.registered')}</th>
                <th>{t('admin.users.role')}</th>
                <th>{t('apiKeys.title')}</th>
                <th><span className="visually-hidden">{t('admin.users.actions')}</span></th>
              </tr>
            </thead>
            <tbody>
              {data.items.map((u) => {
                const protectedAdmin = u.role === 'admin' && u.id !== me?.id
                return (
                  <tr key={u.id}>
                    <td>
                      {u.username}
                      {u.id === me?.id && <span className="text-body-secondary"> ({t('admin.users.you')})</span>}
                    </td>
                    <td>
                      {u.email}
                      {!u.verified && <span className="badge text-bg-warning ms-2">{t('admin.users.unverified')}</span>}
                    </td>
                    <td>{u.name}</td>
                    <td className="text-nowrap">{format.date(u.created_at.slice(0, 10))}</td>
                    <td>
                      <select
                        className="form-select form-select-sm role-select"
                        aria-label={t('admin.users.roleOf', { name: u.username })}
                        value={u.role}
                        disabled={protectedAdmin}
                        title={protectedAdmin ? t('admin.users.errors.admin_protected') : undefined}
                        onChange={(e) => void changeRole(u, e.target.value as Role)}
                      >
                        {ROLES.map((r) => <option key={r} value={r}>{t(`enums.role.${r}`)}</option>)}
                      </select>
                    </td>
                    <td>
                      {(u.api_key_count > 0 || u.role !== 'user') && (
                        <button type="button" className="btn btn-sm btn-outline-secondary text-nowrap"
                          onClick={() => setKeysOf(u)}>
                          {t('apiKeys.button', { count: u.api_key_count })}
                        </button>
                      )}
                    </td>
                    <td className="text-end">
                      {u.role !== 'admin' && (
                        <button type="button" className="btn btn-sm btn-outline-danger text-nowrap"
                          aria-label={t('admin.users.deleteOf', { name: u.username })}
                          onClick={() => void deleteUser(u)}>
                          {t('admin.users.delete')}
                        </button>
                      )}
                    </td>
                  </tr>
                )
              })}
            </tbody>
          </table>
        </div>
      )}
      {data && <Pagination page={data.page} pages={data.pages} />}
      {keysOf && <UserApiKeysDialog user={keysOf} onClose={() => { setKeysOf(null); load() }} />}
    </>
  )
}
