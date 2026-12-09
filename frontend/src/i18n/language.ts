import type { Language } from '../api/auth'

export const LANGUAGES: Language[] = ['de', 'en']
export const FALLBACK_LANGUAGE: Language = 'en'
export const STORAGE_KEY = 'juggertube.language'

export function isLanguage(value: unknown): value is Language {
  return typeof value === 'string' && (LANGUAGES as string[]).includes(value)
}

/**
 * Sprache ohne Login (seiten.md, Sprache):
 * im Browser gespeicherte Wahl > Browsersprache (de/en) > Englisch.
 * Eingeloggt hat User.language Vorrang (siehe AuthProvider).
 */
export function detectLanguage(
  stored: string | null = readStoredLanguage(),
  browserLanguages: readonly string[] = navigator.languages ?? [navigator.language],
): Language {
  if (isLanguage(stored)) return stored
  for (const browserLanguage of browserLanguages) {
    const base = browserLanguage.toLowerCase().split('-')[0]
    if (isLanguage(base)) return base
  }
  return FALLBACK_LANGUAGE
}

export function readStoredLanguage(): string | null {
  try {
    return localStorage.getItem(STORAGE_KEY)
  } catch {
    return null
  }
}

export function storeLanguage(language: Language): void {
  try {
    localStorage.setItem(STORAGE_KEY, language)
  } catch {
    // z. B. privater Modus: Wahl gilt dann nur für diese Sitzung
  }
}
