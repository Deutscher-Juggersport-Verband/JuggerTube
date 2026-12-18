import { screen } from '@testing-library/react'
import App from '../App'
import { makeUser, mockFetch, renderApp } from '../test/utils'

describe('Zugriffsschutz', () => {
  it('leitet Gäste von geschützten Seiten zum Login mit Rücksprung', () => {
    renderApp(<App />, { route: '/account' })
    expect(screen.getByTestId('location')).toHaveTextContent('/login?next=%2Faccount')
  })

  it('verweigert USER den Zugriff auf Moderatoren-Seiten', () => {
    renderApp(<App />, { route: '/pending', user: makeUser() })
    expect(screen.getByRole('heading', { name: 'Kein Zugriff' })).toBeInTheDocument()
  })

  it('verweigert MODERATOR den Zugriff auf Admin-Seiten', () => {
    renderApp(<App />, { route: '/admin/users', user: makeUser({ role: 'moderator' }) })
    expect(screen.getByRole('heading', { name: 'Kein Zugriff' })).toBeInTheDocument()
  })

  it('verweigert MODERATOR den Datenexport', () => {
    renderApp(<App />, { route: '/admin/export', user: makeUser({ role: 'moderator' }) })
    expect(screen.getByRole('heading', { name: 'Kein Zugriff' })).toBeInTheDocument()
  })

  it('lässt ADMIN auf Admin-Seiten', () => {
    renderApp(<App />, { route: '/admin/deleted', user: makeUser({ role: 'admin' }) })
    expect(screen.getByRole('heading', { name: 'Gelöschte Einträge' })).toBeInTheDocument()
  })

  it('leitet eingeloggte User von Gast-Seiten zur Startseite', () => {
    renderApp(<App />, { route: '/register', user: makeUser() })
    expect(screen.getByTestId('location')).toHaveTextContent(/^\/$/)
  })

  it('zeigt öffentliche Seiten allen', () => {
    const empty = { body: { items: [] } }
    mockFetch({ 'GET /channels/options': empty, 'GET /teams/options': empty, 'GET /tournaments/options': empty })
    renderApp(<App />, { route: '/submit' })
    expect(screen.getByRole('heading', { name: 'Video einreichen' })).toBeInTheDocument()
  })

  it('zeigt eine 404-Seite für unbekannte Pfade', () => {
    renderApp(<App />, { route: '/gibt-es-nicht' })
    expect(screen.getByRole('heading', { name: 'Seite nicht gefunden' })).toBeInTheDocument()
  })
})
