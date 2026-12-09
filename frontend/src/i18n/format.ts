import { useTranslation } from 'react-i18next'

/** Datum (YYYY-MM-DD) bzw. Zeitpunkt in der Sprache der Oberfläche */
export function useFormat() {
  const { i18n } = useTranslation()
  return {
    date: (value: string | null | undefined) =>
      value ? new Date(`${value}T00:00:00`).toLocaleDateString(i18n.language, { dateStyle: 'medium' }) : '',
    dateTime: (value: string | null | undefined) =>
      value ? new Date(value).toLocaleString(i18n.language, { dateStyle: 'medium', timeStyle: 'short' }) : '',
  }
}
