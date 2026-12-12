import { useState } from 'react'
import { useTranslation } from 'react-i18next'
import { Link } from 'react-router'
import { useAuth } from '../auth/AuthContext'
import { ErrorAlert, Field, SubmitButton } from '../components/forms'
import { useSubmit } from '../components/useSubmit'

export default function LoginPage() {
  const { t } = useTranslation()
  const { login } = useAuth()
  const [identifier, setIdentifier] = useState('')
  const [password, setPassword] = useState('')

  const { busy, error, onSubmit, fieldErrors } = useSubmit(async () => {
    // Weiterleitung übernimmt der Gast-Schutz (RequireRole) inkl. ?next=
    await login(identifier, password)
  })
  const notVerified = error?.errors.some((e) => e.code === 'email_not_verified')

  return (
    <div className="row justify-content-center">
      <div className="col-md-7 col-lg-5 form-card">
        <h1>{t('pages.login')}</h1>
        <form onSubmit={onSubmit} noValidate>
          <ErrorAlert error={error}>
            {notVerified && (
              <div className="mt-2">
                <Link to="/verify-email">{t('login.resendVerification')}</Link>
              </div>
            )}
          </ErrorAlert>
          <Field name="login" label={t('fields.login')} value={identifier}
            onChange={(e) => setIdentifier(e.target.value)} error={fieldErrors.login}
            autoComplete="username" required />
          <Field name="password" type="password" label={t('fields.password')} value={password}
            onChange={(e) => setPassword(e.target.value)} error={fieldErrors.password}
            autoComplete="current-password" required />
          <SubmitButton busy={busy}>{t('login.submit')}</SubmitButton>
        </form>
        <ul className="list-unstyled auth-links">
          <li><Link to="/reset-password">{t('login.forgotPassword')}</Link></li>
          <li><Link to="/verify-email">{t('login.resendVerification')}</Link></li>
          <li>
            {t('login.noAccount')} <Link to="/register">{t('nav.register')}</Link>
          </li>
        </ul>
      </div>
    </div>
  )
}
