import { useTranslation } from 'react-i18next'

export default function Loading() {
  const { t } = useTranslation()
  return (
    <div className="d-flex align-items-center gap-2 py-4" role="status">
      <div className="spinner-border spinner-border-sm" aria-hidden="true" />
      <span>{t('common.loading')}</span>
    </div>
  )
}
