import { useId, useMemo, useRef, useState } from 'react'
import { useTranslation } from 'react-i18next'

export interface Option {
  value: number
  label: string
  /** weitere Suchbegriffe, z. B. Aliase; werden nicht angezeigt */
  keywords?: string[]
}

interface Props {
  id: string
  label: string
  options: Option[]
  value: number | null
  onChange: (value: number | null) => void
  required?: boolean
  error?: string
  hint?: React.ReactNode
  action?: React.ReactNode
}

const MAX_SHOWN = 50

/** Auswahlliste mit Suchfeld: Tippen filtert, Klick wählt aus */
export default function SearchableSelect({ id, label, options, value, onChange, required, error, hint, action }: Props) {
  const { t } = useTranslation()
  const listId = useId()
  const [query, setQuery] = useState('')
  const [open, setOpen] = useState(false)
  const [active, setActive] = useState(0)
  const blurTimer = useRef<number | undefined>(undefined)

  const selected = options.find((o) => o.value === value) ?? null
  const filtered = useMemo(() => {
    const q = query.trim().toLowerCase()
    const matches = (text: string) => text.toLowerCase().includes(q)
    return options.filter((o) => matches(o.label) || o.keywords?.some(matches)).slice(0, MAX_SHOWN)
  }, [options, query])

  const choose = (option: Option) => {
    onChange(option.value)
    setQuery('')
    setOpen(false)
  }

  const onKeyDown = (event: React.KeyboardEvent<HTMLInputElement>) => {
    if (event.key === 'ArrowDown') {
      event.preventDefault()
      setOpen(true)
      setActive((a) => Math.min(a + 1, filtered.length - 1))
    } else if (event.key === 'ArrowUp') {
      event.preventDefault()
      setActive((a) => Math.max(a - 1, 0))
    } else if (event.key === 'Enter' && open && filtered[active]) {
      event.preventDefault()
      choose(filtered[active])
    } else if (event.key === 'Escape') {
      setOpen(false)
    }
  }

  return (
    <div className="mb-3 position-relative">
      <div className="d-flex justify-content-between align-items-end">
        <label htmlFor={id} className="form-label">
          {label}
          {required && <span className="text-danger"> *</span>}
        </label>
        {action}
      </div>
      <div className="input-group has-validation">
        <input
          id={id}
          type="text"
          role="combobox"
          aria-expanded={open}
          aria-controls={listId}
          aria-autocomplete="list"
          autoComplete="off"
          className={`form-control ${error ? 'is-invalid' : ''}`}
          placeholder={selected ? selected.label : t('select.search')}
          value={open ? query : (selected?.label ?? '')}
          onFocus={() => { setOpen(true); setActive(0) }}
          onBlur={() => { blurTimer.current = window.setTimeout(() => setOpen(false), 150) }}
          onChange={(e) => { setQuery(e.target.value); setOpen(true); setActive(0) }}
          onKeyDown={onKeyDown}
        />
        {selected && (
          <button type="button" className="btn btn-outline-secondary" aria-label={t('select.clear')}
            onClick={() => onChange(null)}>
            ×
          </button>
        )}
        {error && <div className="invalid-feedback">{error}</div>}
      </div>
      {open && (
        <ul id={listId} role="listbox" className="list-group position-absolute w-100 shadow-sm searchable-select-list">
          {filtered.length === 0 && <li className="list-group-item text-body-secondary">{t('select.noResults')}</li>}
          {filtered.map((option, index) => (
            <li
              key={option.value}
              role="option"
              aria-selected={option.value === value}
              className={`list-group-item list-group-item-action ${index === active ? 'active' : ''}`}
              onMouseDown={(e) => { e.preventDefault(); window.clearTimeout(blurTimer.current); choose(option) }}
            >
              {option.label}
            </li>
          ))}
        </ul>
      )}
      {hint && !error && <div className="form-text">{hint}</div>}
    </div>
  )
}
