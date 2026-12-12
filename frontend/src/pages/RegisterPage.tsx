import { useState } from 'react'
import { useTranslation } from 'react-i18next'
import { Link } from 'react-router'
import { authApi } from '../api/auth'
import { isLanguage } from '../i18n/language'
import { ErrorAlert, Field, SubmitButton, SuccessAlert } from '../components/forms'
import { useSubmit } from '../components/useSubmit'

export default function RegisterPage() {
  const { t, i18n } = useTranslation()
  const [form, setForm] = useState({ username: '', email: '', password: '', password_confirm: '' })
  const [done, setDone] = useState(false)
  const update = (key: keyof typeof form) => (e: React.ChangeEvent<HTMLInputElement>) =>
    setForm({ ...form, [key]: e.target.value })

  const { busy, error, onSubmit, fieldErrors } = useSubmit(async () => {
    // Sprache der Bestätigungsmail und des Accounts: aktuell aktive Sprache
    const language = isLanguage(i18n.language) ? i18n.language : 'en'
    await authApi.register({ ...form, language })
    setDone(true)
  })

  return (
    <div className="row justify-content-center">
      <div className="col-md-7 col-lg-5 form-card">
        <h1>{t('pages.register')}</h1>
        {done ? (
          <SuccessAlert>{t('register.success')}</SuccessAlert>
        ) : (
          <form onSubmit={onSubmit} noValidate>
            <ErrorAlert error={error} />
            <Field name="username" label={t('fields.username')} hint={t('hints.username')}
              value={form.username} onChange={update('username')} error={fieldErrors.username}
              autoComplete="username" required />
            <Field name="email" type="email" label={t('fields.email')} value={form.email}
              onChange={update('email')} error={fieldErrors.email} autoComplete="email" required />
            <Field name="password" type="password" label={t('fields.password')}
              hint={t('hints.password')} value={form.password} onChange={update('password')}
              error={fieldErrors.password} autoComplete="new-password" required />
            <Field name="password_confirm" type="password" label={t('fields.passwordConfirm')}
              value={form.password_confirm} onChange={update('password_confirm')}
              error={fieldErrors.password_confirm} autoComplete="new-password" required />
            <SubmitButton busy={busy}>{t('register.submit')}</SubmitButton>
          </form>
        )}
        <p className="auth-links">
          {t('register.haveAccount')} <Link to="/login">{t('nav.login')}</Link>
        </p>
      </div>
    </div>
  )
}
