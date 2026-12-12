import { useEffect, useRef, useState } from 'react'
import { useTranslation } from 'react-i18next'
import { Link, useSearchParams } from 'react-router'
import { authApi } from '../api/auth'
import { ApiError } from '../api/client'
import { useAuth } from '../auth/AuthContext'
import { ErrorAlert, Field, SubmitButton, SuccessAlert } from '../components/forms'
import Loading from '../components/Loading'
import { useSubmit } from '../components/useSubmit'
import { isLanguage } from '../i18n/language'

/**
 * Mit ?token=…: Link aus der Bestätigungsmail einlösen (Registrierung oder neue E-Mail).
 * Ohne Token: Bestätigungsmail erneut anfordern.
 */
export default function VerifyEmailPage() {
  const { t } = useTranslation()
  const [params] = useSearchParams()
  const token = params.get('token')
  return (
    <div className="row justify-content-center">
      <div className="col-md-7 col-lg-5 form-card">
        <h1>{t('pages.verifyEmail')}</h1>
        {token ? <ConfirmToken token={token} /> : <ResendForm />}
      </div>
    </div>
  )
}

function ConfirmToken({ token }: { token: string }) {
  const { t } = useTranslation()
  const { user, setUser } = useAuth()
  const [state, setState] = useState<'checking' | 'done' | ApiError>('checking')
  const started = useRef(false)

  useEffect(() => {
    if (started.current) return // Token nur einmal einlösen (StrictMode)
    started.current = true
    authApi
      .verifyEmail(token)
      .then(async () => {
        setState('done')
        const current = await authApi.me().catch(() => null)
        if (current) setUser(current)
      })
      .catch((error) => setState(error instanceof ApiError ? error : new ApiError(0, [])))
  }, [token, setUser])

  if (state === 'checking') return <Loading />
  if (state instanceof ApiError) {
    return (
      <>
        <ErrorAlert error={state} />
        <ResendForm />
      </>
    )
  }
  return (
    <SuccessAlert>
      {t('verify.success')}{' '}
      {user ? <Link to="/account">{t('verify.toAccount')}</Link> : <Link to="/login">{t('verify.toLogin')}</Link>}
    </SuccessAlert>
  )
}

function ResendForm() {
  const { t, i18n } = useTranslation()
  const [email, setEmail] = useState('')
  const [done, setDone] = useState(false)
  const { busy, error, onSubmit, fieldErrors } = useSubmit(async () => {
    await authApi.resendVerification(email, isLanguage(i18n.language) ? i18n.language : 'en')
    setDone(true)
  })

  if (done) return <SuccessAlert>{t('verify.resendSuccess')}</SuccessAlert>
  return (
    <form onSubmit={onSubmit} noValidate>
      <h2 className="h5">{t('verify.resendTitle')}</h2>
      <ErrorAlert error={error} />
      <Field name="email" type="email" label={t('fields.email')} value={email}
        onChange={(e) => setEmail(e.target.value)} error={fieldErrors.email} autoComplete="email" required />
      <SubmitButton busy={busy}>{t('verify.resendSubmit')}</SubmitButton>
    </form>
  )
}
