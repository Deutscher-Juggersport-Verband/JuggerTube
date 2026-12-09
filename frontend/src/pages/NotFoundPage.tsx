import { useTranslation } from 'react-i18next'
import { Link } from 'react-router'

export default function NotFoundPage() {
  const { t } = useTranslation()
  return (
    <>
      <h1>{t('pages.notFound')}</h1>
      <p>{t('common.notFoundText')}</p>
      <Link to="/">{t('common.toHome')}</Link>
    </>
  )
}
