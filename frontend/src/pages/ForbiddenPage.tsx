import { useTranslation } from 'react-i18next'
import { Link } from 'react-router'

export default function ForbiddenPage() {
  const { t } = useTranslation()
  return (
    <>
      <h1>{t('pages.forbidden')}</h1>
      <p>{t('common.forbiddenText')}</p>
      <Link to="/">{t('common.toHome')}</Link>
    </>
  )
}
