import { useTranslation } from 'react-i18next'

/** Seiten, deren Inhalt in späteren Meilensteinen folgt */
export default function PlaceholderPage({ titleKey }: { titleKey: string }) {
  const { t } = useTranslation()
  return (
    <>
      <h1>{t(titleKey)}</h1>
      <p className="text-body-secondary">{t('common.comingSoon')}</p>
    </>
  )
}
