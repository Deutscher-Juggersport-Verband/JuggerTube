import { useTranslation } from 'react-i18next'
import { useAuth } from '../auth/AuthContext'
import { LANGUAGES } from '../i18n/language'

export default function LanguageSwitcher() {
  const { t, i18n } = useTranslation()
  const { changeLanguage } = useAuth()

  return (
    <div className="btn-group btn-group-sm" role="group" aria-label={t('language.label')}>
      {LANGUAGES.map((language) => (
        <button
          key={language}
          type="button"
          className={`btn ${i18n.language === language ? 'btn-light' : 'btn-outline-light'}`}
          aria-pressed={i18n.language === language}
          title={t(`language.${language}`)}
          onClick={() => void changeLanguage(language)}
        >
          {language.toUpperCase()}
        </button>
      ))}
    </div>
  )
}
