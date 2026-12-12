import { Fragment } from 'react'
import { useTranslation } from 'react-i18next'
import { useSearchParams } from 'react-router'

/** Aktuelle Seite aus der URL (?page=N) */
export function usePageParam(name = 'page'): number {
  const [params] = useSearchParams()
  const page = Number(params.get(name) ?? '1')
  return Number.isInteger(page) && page > 0 ? page : 1
}

/** Klassische Seitennavigation; Seite steht in der URL (seiten.md, Paginierung) */
export default function Pagination({ page, pages, name = 'page' }: { page: number; pages: number; name?: string }) {
  const { t } = useTranslation()
  const [params, setParams] = useSearchParams()
  if (pages <= 1) return null

  const go = (target: number) => {
    const next = new URLSearchParams(params)
    if (target === 1) next.delete(name)
    else next.set(name, String(target))
    setParams(next)
  }
  // Seiten um die aktuelle herum, dazu erste und letzte
  const numbers = Array.from({ length: pages }, (_, i) => i + 1).filter(
    (n) => n === 1 || n === pages || Math.abs(n - page) <= 2,
  )

  return (
    <nav aria-label={t('pagination.label')}>
      <ul className="pagination flex-wrap">
        <li className={`page-item ${page <= 1 ? 'disabled' : ''}`}>
          <button type="button" className="page-link" onClick={() => go(page - 1)} disabled={page <= 1}>
            {t('pagination.previous')}
          </button>
        </li>
        {numbers.map((n, index) => (
          <Fragment key={n}>
            {index > 0 && n - numbers[index - 1] > 1 && (
              <li className="page-item disabled" aria-hidden="true">
                <span className="page-link">…</span>
              </li>
            )}
            <li className={`page-item ${n === page ? 'active' : ''}`}>
              <button type="button" className="page-link" onClick={() => go(n)}
                aria-current={n === page ? 'page' : undefined}>
                {n}
              </button>
            </li>
          </Fragment>
        ))}
        <li className={`page-item ${page >= pages ? 'disabled' : ''}`}>
          <button type="button" className="page-link" onClick={() => go(page + 1)} disabled={page >= pages}>
            {t('pagination.next')}
          </button>
        </li>
      </ul>
    </nav>
  )
}
