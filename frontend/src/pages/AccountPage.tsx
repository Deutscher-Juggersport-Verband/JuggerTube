import { useRef, useState } from 'react'
import { useTranslation } from 'react-i18next'
import { useNavigate } from 'react-router'
import { accountApi } from '../api/auth'
import type { User } from '../api/auth'
import { hasRole, useAuth } from '../auth/AuthContext'
import ApiKeysSection from '../components/ApiKeysSection'
import Avatar from '../components/Avatar'
import OwnSubmissions from '../components/OwnSubmissions'
import { ErrorAlert, Field, SubmitButton, SuccessAlert } from '../components/forms'
import { errorText } from '../i18n'
import { useSubmit } from '../components/useSubmit'

/** Kontoseite; API-Keys nur für MODERATOR/ADMIN */
export default function AccountPage() {
  const { t } = useTranslation()
  const { user } = useAuth()
  if (!user) return null

  return (
    <>
      <h1>{t('pages.account')}</h1>
      <div className="row g-4">
        <div className="col-lg-6">
          <ProfileSection user={user} />
        </div>
        <div className="col-lg-6">
          <EmailSection user={user} />
          <PasswordSection />
          <DeleteSection />
        </div>
      </div>
      <Section title={t('account.submissions')}>
        <OwnSubmissions />
      </Section>
      {hasRole(user, 'moderator') && (
        <Section title={t('apiKeys.title')}>
          <ApiKeysSection />
        </Section>
      )}
    </>
  )
}

function Section({ title, children }: { title: string; children: React.ReactNode }) {
  return (
    <section className="card mb-4">
      <div className="card-body">
        <h2 className="h5 card-title">{title}</h2>
        {children}
      </div>
    </section>
  )
}

function ProfileSection({ user }: { user: User }) {
  const { t, i18n } = useTranslation()
  const { setUser } = useAuth()
  const [name, setName] = useState(user.name ?? '')
  const [username, setUsername] = useState(user.username)
  const [saved, setSaved] = useState(false)
  const fileInput = useRef<HTMLInputElement>(null)

  const profile = useSubmit(async () => {
    setSaved(false)
    setUser(await accountApi.update({ name, username }))
    setSaved(true)
  })
  const picture = useSubmit(async () => {
    const file = fileInput.current?.files?.[0]
    if (!file) return
    setUser(await accountApi.uploadPicture(file))
    if (fileInput.current) fileInput.current.value = ''
  })
  const removePicture = useSubmit(async () => setUser(await accountApi.removePicture()))
  const pictureError = picture.error?.fields.picture ?? removePicture.error?.fields.picture

  return (
    <Section title={t('account.profile')}>
      <div className="d-flex align-items-center gap-3 mb-3">
        <Avatar user={user} size={96} />
        <div>
          <label htmlFor="field-picture" className="form-label">{t('fields.picture')}</label>
          <input id="field-picture" ref={fileInput} type="file" name="picture"
            accept="image/jpeg,image/png,image/webp"
            className={`form-control form-control-sm ${pictureError ? 'is-invalid' : ''}`}
            onChange={() => void picture.onSubmit()} disabled={picture.busy} />
          {pictureError ? (
            <div className="invalid-feedback">{errorText(i18n, pictureError)}</div>
          ) : (
            <div className="form-text">{t('hints.picture')}</div>
          )}
          {user.picture_url && (
            <button type="button" className="btn btn-link btn-sm px-0"
              onClick={() => void removePicture.onSubmit()}>
              {t('account.removePicture')}
            </button>
          )}
        </div>
      </div>

      <p className="mb-3">
        {t('account.role')}: <strong>{t(`enums.role.${user.role}`)}</strong>
      </p>

      <form onSubmit={profile.onSubmit} noValidate>
        <ErrorAlert error={profile.error} />
        {saved && <SuccessAlert>{t('common.saved')}</SuccessAlert>}
        <Field name="name" label={t('fields.name')} value={name}
          onChange={(e) => setName(e.target.value)} error={profile.fieldErrors.name} />
        <Field name="username" label={t('fields.username')} hint={t('hints.username')}
          value={username} onChange={(e) => setUsername(e.target.value)}
          error={profile.fieldErrors.username} autoComplete="username" />
        <SubmitButton busy={profile.busy}>{t('common.save')}</SubmitButton>
      </form>
    </Section>
  )
}

function EmailSection({ user }: { user: User }) {
  const { t } = useTranslation()
  const { setUser } = useAuth()
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [sent, setSent] = useState(false)

  const { busy, error, onSubmit, fieldErrors } = useSubmit(async () => {
    setUser(await accountApi.changeEmail(email, password))
    setSent(true)
    setEmail('')
    setPassword('')
  })

  return (
    <Section title={t('account.emailTitle')}>
      <p>{t('fields.email')}: <strong data-testid="current-email">{user.email}</strong></p>
      {user.pending_email && (
        <div className="alert alert-info">{t('account.pendingEmail', { email: user.pending_email })}</div>
      )}
      {sent && <SuccessAlert>{t('account.emailSent')}</SuccessAlert>}
      <form onSubmit={onSubmit} noValidate>
        <ErrorAlert error={error} />
        <Field name="email" id="field-new-email" type="email" label={t('fields.email')} value={email}
          onChange={(e) => setEmail(e.target.value)} error={fieldErrors.email} autoComplete="email" />
        <Field name="current_password" id="field-email-password" type="password"
          label={t('fields.currentPassword')} value={password}
          onChange={(e) => setPassword(e.target.value)} error={fieldErrors.current_password}
          autoComplete="current-password" />
        <SubmitButton busy={busy}>{t('account.emailSubmit')}</SubmitButton>
      </form>
    </Section>
  )
}

function PasswordSection() {
  const { t } = useTranslation()
  const [form, setForm] = useState({ current: '', next: '', confirm: '' })
  const [done, setDone] = useState(false)

  const { busy, error, onSubmit, fieldErrors } = useSubmit(async () => {
    setDone(false)
    await accountApi.changePassword(form.current, form.next, form.confirm)
    setForm({ current: '', next: '', confirm: '' })
    setDone(true)
  })

  return (
    <Section title={t('account.passwordTitle')}>
      {done && <SuccessAlert>{t('account.passwordChanged')}</SuccessAlert>}
      <form onSubmit={onSubmit} noValidate>
        <ErrorAlert error={error} />
        <Field name="current_password" id="field-password-current" type="password"
          label={t('fields.currentPassword')} value={form.current}
          onChange={(e) => setForm({ ...form, current: e.target.value })}
          error={fieldErrors.current_password} autoComplete="current-password" />
        <Field name="new_password" type="password" label={t('fields.newPassword')}
          hint={t('hints.password')} value={form.next}
          onChange={(e) => setForm({ ...form, next: e.target.value })}
          error={fieldErrors.new_password} autoComplete="new-password" />
        <Field name="new_password_confirm" type="password" label={t('fields.newPasswordConfirm')}
          value={form.confirm} onChange={(e) => setForm({ ...form, confirm: e.target.value })}
          error={fieldErrors.new_password_confirm} autoComplete="new-password" />
        <SubmitButton busy={busy}>{t('account.passwordSubmit')}</SubmitButton>
      </form>
    </Section>
  )
}

function DeleteSection() {
  const { t } = useTranslation()
  const { setUser } = useAuth()
  const navigate = useNavigate()
  const [password, setPassword] = useState('')

  const { busy, error, onSubmit, fieldErrors } = useSubmit(async () => {
    if (!window.confirm(t('account.deleteConfirm'))) return
    await accountApi.delete(password)
    setUser(null)
    navigate('/', { replace: true })
  })

  return (
    <Section title={t('account.deleteTitle')}>
      <p>{t('account.deleteText')}</p>
      <form onSubmit={onSubmit} noValidate>
        <ErrorAlert error={error} />
        <Field name="current_password" id="field-delete-password" type="password"
          label={t('fields.currentPassword')} value={password}
          onChange={(e) => setPassword(e.target.value)} error={fieldErrors.current_password}
          autoComplete="current-password" />
        <button type="submit" className="btn btn-danger" disabled={busy}>
          {t('account.deleteSubmit')}
        </button>
      </form>
    </Section>
  )
}
