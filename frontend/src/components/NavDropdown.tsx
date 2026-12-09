import { useEffect, useRef, useState } from 'react'
import type { ReactNode } from 'react'

/** Bootstrap-Dropdown ohne Bootstrap-JavaScript */
export default function NavDropdown({ label, children }: { label: string; children: ReactNode }) {
  const [open, setOpen] = useState(false)
  const ref = useRef<HTMLLIElement>(null)

  useEffect(() => {
    if (!open) return
    const close = (event: MouseEvent) => {
      if (!ref.current?.contains(event.target as Node)) setOpen(false)
    }
    document.addEventListener('click', close)
    return () => document.removeEventListener('click', close)
  }, [open])

  return (
    <li className="nav-item dropdown" ref={ref}>
      <button
        type="button"
        className="nav-link dropdown-toggle"
        aria-expanded={open}
        onClick={() => setOpen(!open)}
      >
        {label}
      </button>
      <ul className={`dropdown-menu ${open ? 'show' : ''}`} onClick={() => setOpen(false)}>
        {children}
      </ul>
    </li>
  )
}
