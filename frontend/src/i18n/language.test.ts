import { detectLanguage } from './language'
import de from './de'
import en from './en'

describe('detectLanguage', () => {
  it('nimmt die im Browser gespeicherte Wahl zuerst', () => {
    expect(detectLanguage('en', ['de-DE'])).toBe('en')
  })

  it('nimmt sonst die Browsersprache, falls de oder en', () => {
    expect(detectLanguage(null, ['de-AT', 'en'])).toBe('de')
    expect(detectLanguage(null, ['fr-FR', 'en-GB'])).toBe('en')
  })

  it('fällt auf Englisch zurück', () => {
    expect(detectLanguage(null, ['fr-FR', 'es'])).toBe('en')
    expect(detectLanguage('xx', [])).toBe('en')
  })
})

/** Alle Schlüssel als Pfade, um de und en zu vergleichen */
function keys(object: object, prefix = ''): string[] {
  return Object.entries(object).flatMap(([key, value]) =>
    typeof value === 'object' ? keys(value, `${prefix}${key}.`) : [`${prefix}${key}`],
  )
}

describe('Übersetzungen', () => {
  it('haben in de und en dieselben Schlüssel', () => {
    expect(keys(en).sort()).toEqual(keys(de).sort())
  })

  it('enthalten alle Enum-Werte aus datenmodell.md', () => {
    const enums = {
      category: ['analysis', 'awards', 'highlights', 'match', 'other', 'podcast', 'reports', 'song', 'sparbuilding', 'training'],
      gameSystem: ['nrw', 'stones', 'sets'],
      weaponType: ['longsword', 'qtip', 'chain', 'shield', 'staff', 'qwik'],
      status: ['pending', 'approved', 'declined'],
      role: ['user', 'moderator', 'admin'],
    }
    for (const translations of [de, en]) {
      for (const [name, values] of Object.entries(enums)) {
        expect(Object.keys(translations.enums[name as keyof typeof enums]).sort()).toEqual([...values].sort())
      }
    }
  })
})
