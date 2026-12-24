import { useTranslation } from 'react-i18next'
import privacyHtml from '../legal/datenschutz.html?raw'
import { useLegalScroll } from '../legal/useLegalScroll'

/** Datenschutzerklärung; den Rechtstext (statisches HTML aus dem Generator) gibt es nur auf Deutsch. */
export default function PrivacyPage() {
  const { t } = useTranslation()
  useLegalScroll()
  return (
    <div className="form-card legal-text">
      <h1>{t('pages.privacy')}</h1>
      <div lang="de" dangerouslySetInnerHTML={{ __html: privacyHtml }} />
    </div>
  )
}
