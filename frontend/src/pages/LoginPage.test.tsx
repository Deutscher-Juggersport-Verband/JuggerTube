import { screen, waitFor } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { makeUser, mockFetch, renderApp } from '../test/utils'
import App from '../App'

async function submit(login = 'anna', password = 'geheim-geheim') {
  await userEvent.type(screen.getByLabelText('Benutzername oder E-Mail-Adresse'), login)
  await userEvent.type(screen.getByLabelText('Passwort'), password)
  await userEvent.click(screen.getByRole('button', { name: 'Anmelden' }))
}

// Seiten nach der Weiterleitung (Startseite, Konto) laden eigene Daten
const AFTER_LOGIN = {
  'GET /videos': { body: { items: [], page: 1, per_page: 20, total: 0, pages: 1 } },
  'GET /channels/options': { body: { items: [] } },
  'GET /account/videos?page=1': { body: { items: [], page: 1, per_page: 20, total: 0, pages: 1 } },
}

describe('LoginPage', () => {
  it('meldet an, übernimmt die Sprache des Users und springt zurück', async () => {
    mockFetch({ ...AFTER_LOGIN, 'POST /auth/login': { body: { user: makeUser({ language: 'en' }) } } })
    const { i18n } = renderApp(<App />, { route: '/login?next=%2Faccount' })

    await submit()

    await waitFor(() => expect(screen.getByTestId('location')).toHaveTextContent('/account'))
    expect(i18n.language).toBe('en')
  })

  it('springt nicht auf fremde Adressen zurück', async () => {
    mockFetch({ ...AFTER_LOGIN, 'POST /auth/login': { body: { user: makeUser() } } })
    renderApp(<App />, { route: '/login?next=%2F%2Fevil.example' })
    await submit()
    await waitFor(() => expect(screen.getByTestId('location')).toHaveTextContent(/^\/$/))
  })

  it('zeigt falsche Zugangsdaten an', async () => {
    mockFetch({
      'POST /auth/login': {
        status: 401,
        body: { errors: [{ code: 'invalid_credentials', message: 'x' }] },
      },
    })
    renderApp(<App />, { route: '/login' })
    await submit()
    expect(await screen.findByRole('alert')).toHaveTextContent('Benutzername/E-Mail oder Passwort ist falsch.')
  })

  it('zeigt die Sperre mit Zeitpunkt an', async () => {
    mockFetch({
      'POST /auth/login': {
        status: 403,
        body: { errors: [{ code: 'account_locked', message: 'x', locked_until: '2026-12-09T20:00:00Z' }] },
      },
    })
    renderApp(<App />, { route: '/login' })
    await submit()
    const alert = await screen.findByRole('alert')
    expect(alert).toHaveTextContent('gesperrt bis')
    expect(alert).toHaveTextContent('2026')
  })

  it('bietet bei unbestätigter E-Mail das erneute Senden an', async () => {
    mockFetch({
      'POST /auth/login': {
        status: 403,
        body: { errors: [{ code: 'email_not_verified', message: 'x' }] },
      },
    })
    renderApp(<App />, { route: '/login' })
    await submit()
    const alert = await screen.findByRole('alert')
    expect(alert).toHaveTextContent('noch nicht bestätigt')
    expect(alert.querySelector('a[href="/verify-email"]')).not.toBeNull()
  })
})
