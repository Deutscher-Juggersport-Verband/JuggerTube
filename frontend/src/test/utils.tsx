import { render } from '@testing-library/react'
import type { ReactElement } from 'react'
import { I18nextProvider } from 'react-i18next'
import { MemoryRouter, Route, Routes, useLocation } from 'react-router'
import { vi } from 'vitest'
import type { Language, Role, User } from '../api/auth'
import { AuthProvider } from '../auth/AuthContext'
import { CONSENT_KEY, CONSENT_VERSION, ConsentProvider } from '../consent/ConsentContext'
import { createI18n } from '../i18n'

export function makeUser(overrides: Partial<User> = {}): User {
  return {
    id: 1,
    username: 'anna',
    email: 'anna@example.org',
    pending_email: null,
    name: null,
    picture_url: null,
    role: 'user' as Role,
    language: 'de' as Language,
    ...overrides,
  }
}

/** Zeigt den aktuellen Pfad, um Weiterleitungen zu prüfen */
function LocationProbe() {
  const location = useLocation()
  return <div data-testid="location">{location.pathname + location.search}</div>
}

interface Options {
  user?: User | null
  route?: string
  language?: Language
  /** YouTube-Einwilligung vorab speichern; undefined = noch keine Entscheidung */
  consent?: boolean
}

export function renderApp(ui: ReactElement, { user = null, route = '/', language = 'de', consent }: Options = {}) {
  if (consent !== undefined) {
    localStorage.setItem(CONSENT_KEY, JSON.stringify({ version: CONSENT_VERSION, youtube: consent, decidedAt: '2025-01-01T00:00:00Z' }))
  }
  const i18n = createI18n(language)
  const result = render(
    <I18nextProvider i18n={i18n}>
      <MemoryRouter initialEntries={[route]}>
        <AuthProvider initialUser={user}>
          <ConsentProvider>
            <Routes>
              <Route path="*" element={ui} />
            </Routes>
            <LocationProbe />
          </ConsentProvider>
        </AuthProvider>
      </MemoryRouter>
    </I18nextProvider>,
  )
  return { ...result, i18n }
}

interface MockResponse {
  status?: number
  body?: unknown
}

/** fetch-Mock: Antworten nach "METHOD /pfad"; gibt den Mock zurück */
export function mockFetch(routes: Record<string, MockResponse | ((body: unknown) => MockResponse)>) {
  const mock = vi.fn(async (input: RequestInfo | URL, init?: RequestInit) => {
    const url = typeof input === 'string' ? input : input.toString()
    const key = `${init?.method ?? 'GET'} ${url.replace(/^\/api/, '')}`
    const handler = routes[key]
    if (!handler) throw new Error(`Unerwarteter Request: ${key}`)
    const body = typeof init?.body === 'string' ? JSON.parse(init.body) : init?.body
    const { status = 200, body: responseBody = {} } =
      typeof handler === 'function' ? handler(body) : handler
    return new Response(status === 204 ? null : JSON.stringify(responseBody), {
      status,
      headers: { 'Content-Type': 'application/json' },
    })
  })
  vi.stubGlobal('fetch', mock)
  return mock
}
