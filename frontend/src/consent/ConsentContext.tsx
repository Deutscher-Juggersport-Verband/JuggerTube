import { createContext, useCallback, useContext, useMemo, useState } from 'react'
import type { ReactNode } from 'react'

/**
 * Einwilligung für externe Inhalte (DSGVO / § 25 TDDDG).
 * YouTube-Vorschaubilder und -Player werden erst nach Zustimmung geladen.
 * Die Entscheidung selbst liegt im localStorage (technisch notwendig, kein Tracking).
 */
export const CONSENT_KEY = 'jt-consent'
/** Erhöhen, wenn neue Dienste dazukommen: alte Entscheidungen werden dann neu abgefragt. */
export const CONSENT_VERSION = 1

export interface StoredConsent {
  version: number
  youtube: boolean
  decidedAt: string
}

function readConsent(): StoredConsent | null {
  try {
    const raw = localStorage.getItem(CONSENT_KEY)
    if (!raw) return null
    const parsed = JSON.parse(raw) as StoredConsent
    return parsed.version === CONSENT_VERSION && typeof parsed.youtube === 'boolean' ? parsed : null
  } catch {
    return null
  }
}

interface ConsentValue {
  /** true, wenn YouTube-Inhalte geladen werden dürfen */
  youtube: boolean
  /** Banner anzeigen: noch keine Entscheidung oder Einstellungen geöffnet */
  bannerOpen: boolean
  setYoutube: (allowed: boolean) => void
  openSettings: () => void
}

const ConsentContext = createContext<ConsentValue | null>(null)

export function ConsentProvider({ children }: { children: ReactNode }) {
  const [consent, setConsent] = useState<StoredConsent | null>(readConsent)
  const [settingsOpen, setSettingsOpen] = useState(false)

  const setYoutube = useCallback((allowed: boolean) => {
    const next: StoredConsent = { version: CONSENT_VERSION, youtube: allowed, decidedAt: new Date().toISOString() }
    try {
      localStorage.setItem(CONSENT_KEY, JSON.stringify(next))
    } catch {
      // Speichern nicht möglich (z. B. privater Modus): gilt dann nur für diese Sitzung
    }
    setConsent(next)
    setSettingsOpen(false)
  }, [])

  const openSettings = useCallback(() => setSettingsOpen(true), [])

  const value = useMemo<ConsentValue>(
    () => ({ youtube: consent?.youtube ?? false, bannerOpen: consent === null || settingsOpen, setYoutube, openSettings }),
    [consent, settingsOpen, setYoutube, openSettings],
  )
  return <ConsentContext.Provider value={value}>{children}</ConsentContext.Provider>
}

export function useConsent(): ConsentValue {
  const value = useContext(ConsentContext)
  if (!value) throw new Error('useConsent außerhalb von ConsentProvider')
  return value
}
