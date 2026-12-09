import i18next, { type i18n as I18n } from 'i18next'
import { initReactI18next } from 'react-i18next'
import type { ApiError, ApiErrorItem } from '../api/client'
import de from './de'
import en from './en'
import { detectLanguage, FALLBACK_LANGUAGE } from './language'

export const resources = { de: { translation: de }, en: { translation: en } }

export function createI18n(language: string = detectLanguage()): I18n {
  const instance = i18next.createInstance()
  instance.use(initReactI18next).init({
    resources,
    lng: language,
    fallbackLng: FALLBACK_LANGUAGE,
    interpolation: { escapeValue: false }, // React escapt selbst
    initAsync: false,
  })
  instance.on('languageChanged', (lng) => {
    document.documentElement.lang = lng
  })
  document.documentElement.lang = language
  return instance
}

/** Fehlertext zu einem API-Fehler: feldspezifisch > Code > Servertext. */
export function errorText(i18n: I18n, error: ApiErrorItem): string {
  const context = (error.ctx as Record<string, unknown> | undefined) ?? {}
  const options = { ...context, ...error, defaultValue: error.message }
  if (error.field) {
    const key = `fieldErrors.${error.field}.${error.code}`
    if (i18n.exists(key)) return i18n.t(key, options)
  }
  if (error.code === 'account_locked' && typeof error.locked_until === 'string') {
    const until = new Date(error.locked_until).toLocaleString(i18n.language, {
      dateStyle: 'medium',
      timeStyle: 'short',
    })
    return i18n.t('errors.account_locked', { until })
  }
  return i18n.t(`errors.${error.code}`, options)
}

export function generalErrors(i18n: I18n, error: ApiError): string[] {
  return error.general.map((e) => errorText(i18n, e))
}
