import { useEffect } from 'react'

/** Beim Öffnen nach oben scrollen (Links stehen im Seitenfuß) bzw. zum Abschnitt aus der URL (#…). */
export function useLegalScroll() {
  useEffect(() => {
    const target = document.getElementById(window.location.hash.slice(1))
    if (target) target.scrollIntoView({ behavior: 'instant' })
    else window.scrollTo({ top: 0, behavior: 'instant' })
  }, [])
}
