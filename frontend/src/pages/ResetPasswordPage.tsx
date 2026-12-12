import { useState } from 'react'
import { useTranslation } from 'react-i18next'
import { Link, useSearchParams } from 'react-router'
import { authApi } from '../api/auth'
import { ErrorAlert, Field, SubmitButton, SuccessAlert } from '../components/forms'
import { useSubmit } from '../components/useSubmit'
import { isLanguage } from '../i18n/language'

/** Ohne Token: Mail anfordern. Mit ?token=… (Link aus der Mail): neues Passwort setzen. */
export default function ResetPasswordPage() {
  const { t } = useTranslation()
  const [params] = useSearchParams()
  const token = params.get('token')
  return (
    <div className="row justify-content-center">
      <div className="col-md-7 col-lg-5 form-card">
        <h1>{t('pages.resetPassword')}</h1>
        {token ? <NewPasswordForm token={token} /> : <RequestForm />}
      </div>
    </div>
  )
}

function RequestForm() {
  const { t, i18n } = useTranslation()
  const [email, setEmail] = useState('')
  const [done, setDone] = useState(false)
  const { busy, error, onSubmit, fieldErrors } = useSubmit(async () => {
    await authApi.requestPasswordReset(email, isLanguage(i18n.language) ? i18n.language : 'en')
    setDone(true)
  })

  if (done) return <SuccessAlert>{t('reset.requestSuccess')}</SuccessAlert>
  return (
    <form onSubmit={onSubmit} noValidate>
      <p>{t('reset.requestText')}</p>
      <ErrorAlert error={error} />
      <Field name="email" type="email" label={t('fields.email')} value={email}
        onChange={(e) => setEmail(e.target.value)} error={fieldErrors.email} autoComplete="email" required />
      <SubmitButton busy={busy}>{t('reset.requestSubmit')}</SubmitButton>
    </form>
  )
}

function NewPasswordForm({ token }: { token: string }) {
  const { t } = useTranslation()
  const [password, setPassword] = useState('')
  const [confirm, setConfirm] = useState('')
  const [done, setDone] = useState(false)
  const { busy, error, onSubmit, fieldErrors } = useSubmit(async () => {
    await authApi.confirmPasswordReset(token, password, confirm)
    setDone(true)
  })

  if (done) {
    return (
      <SuccessAlert>
        {t('reset.success')} <Link to="/login">{t('verify.toLogin')}</Link>
      </SuccessAlert>
    )
  }
  return (
    <form onSubmit={onSubmit} noValidate>
      <ErrorAlert error={error}>
        {error?.errors.some((e) => e.code === 'invalid_token') && (
          <div className="mt-2"><Link to="/reset-password">{t('reset.requestSubmit')}</Link></div>
        )}
      </ErrorAlert>
      <Field name="password" type="password" label={t('fields.newPassword')} hint={t('hints.password')}
        value={password} onChange={(e) => setPassword(e.target.value)} error={fieldErrors.password}
        autoComplete="new-password" required />
      <Field name="password_confirm" type="password" label={t('fields.newPasswordConfirm')}
        value={confirm} onChange={(e) => setConfirm(e.target.value)}
        error={fieldErrors.password_confirm} autoComplete="new-password" required />
      <SubmitButton busy={busy}>{t('reset.newPasswordSubmit')}</SubmitButton>
    </form>
  )
}
