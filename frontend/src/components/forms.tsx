import type { InputHTMLAttributes, ReactNode } from 'react'
import { useTranslation } from 'react-i18next'
import type { ApiError, ApiErrorItem } from '../api/client'
import { errorText } from '../i18n'

interface FieldProps extends InputHTMLAttributes<HTMLInputElement> {
  name: string
  label: string
  error?: ApiErrorItem
  hint?: string
}

export function Field({ name, label, error, hint, id, ...input }: FieldProps) {
  const { i18n } = useTranslation()
  const inputId = id ?? `field-${name}`
  return (
    <div className="mb-3">
      <label htmlFor={inputId} className="form-label">
        {label}
      </label>
      <input
        id={inputId}
        name={name}
        className={`form-control ${error ? 'is-invalid' : ''}`}
        aria-invalid={error ? true : undefined}
        aria-describedby={hint ? `${inputId}-hint` : undefined}
        {...input}
      />
      {error && <div className="invalid-feedback">{errorText(i18n, error)}</div>}
      {hint && !error && (
        <div id={`${inputId}-hint`} className="form-text">
          {hint}
        </div>
      )}
    </div>
  )
}

/** Fehler ohne Feldbezug als Alert; optional mit Zusatzinhalt (z. B. Link) */
export function ErrorAlert({ error, children }: { error: ApiError | null; children?: ReactNode }) {
  const { i18n } = useTranslation()
  if (!error || error.general.length === 0) return null
  return (
    <div className="alert alert-danger" role="alert">
      {error.general.map((item) => (
        <div key={item.code}>{errorText(i18n, item)}</div>
      ))}
      {children}
    </div>
  )
}

export function SuccessAlert({ children }: { children: ReactNode }) {
  return (
    <div className="alert alert-success" role="status">
      {children}
    </div>
  )
}

export function SubmitButton({ busy, children }: { busy: boolean; children: ReactNode }) {
  return (
    <button type="submit" className="btn btn-primary" disabled={busy}>
      {busy && <span className="spinner-border spinner-border-sm me-2" aria-hidden="true" />}
      {children}
    </button>
  )
}
