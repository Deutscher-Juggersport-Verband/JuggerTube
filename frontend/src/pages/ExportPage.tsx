import { useTranslation } from 'react-i18next'

const TABLES = ['videos', 'tournaments', 'teams', 'channels', 'users', 'api_keys'] as const

/** Datenexport (ADMIN): ZIP mit einer CSV pro Tabelle; Download über das Session-Cookie */
export default function ExportPage() {
  const { t } = useTranslation()

  return (
    <>
      <h1>{t('pages.export')}</h1>
      <div className="card card-body">
        <p>{t('admin.export.intro')}</p>
        <ul>
          {TABLES.map((table) => (
            <li key={table}><code>{table}.csv</code> – {t(`admin.export.tables.${table}`)}</li>
          ))}
        </ul>
        <p className="text-body-secondary">{t('admin.export.format')}</p>
        <p className="text-body-secondary">{t('admin.export.privacy')}</p>
        <div>
          <a className="btn btn-primary" href="/api/admin/export" download>{t('admin.export.download')}</a>
        </div>
      </div>
    </>
  )
}
