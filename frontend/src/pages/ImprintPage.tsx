import { useTranslation } from 'react-i18next'
import { useLegalScroll } from '../legal/useLegalScroll'

/** Impressum; den Rechtstext gibt es nur auf Deutsch. */
export default function ImprintPage() {
  const { t } = useTranslation()
  useLegalScroll()
  return (
    <div className="form-card legal-text">
      <h1>{t('pages.imprint')}</h1>
      <div lang="de">
        <address>
          Deutscher Juggersportverband e.V.<br />
          Shakespearestr. 2<br />
          04107 Leipzig<br />
          Deutschland
        </address>
        <br />
        <p>
          Vertreten durch:<br />
          Julian Röntgen (Vorsitzender)<br />
          Imke Warnecke (Vorsitzende)<br />
          Jonathan Geißler (Mitglied des Vorstands)<br />
          Arend Rösel (Mitglied des Vorstands)<br />
          Manuel Fischer (Mitglied des Vorstands)<br />
        </p>
        <h2>Kontakt</h2>
        <p>
          E-Mail: <a href="mailto:info@djsv.org">info@djsv.org</a><br />
          Website: <a href="www.juggersportverband.de">www.juggersportverband.de</a>
        </p>
        <h2>Inhaltlich verantwortlich i.S.v. § 18 Abs. 2 MStV</h2>
        <address>
          Deutscher Juggersportverband e.V.<br />
          Julian Röntgen<br />
          Shakespearestr. 2<br />
          04107 Leipzig<br />
          Deutschland
        </address>
      </div>
    </div>
  )
}
