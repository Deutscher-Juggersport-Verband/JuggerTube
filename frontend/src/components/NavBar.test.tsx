import { screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { makeUser, mockFetch, renderApp } from '../test/utils'
import NavBar from './NavBar'

describe('NavBar', () => {
  it('zeigt Gästen Anmelden und Registrieren', () => {
    renderApp(<NavBar />)
    expect(screen.getByRole('link', { name: 'Anmelden' })).toBeInTheDocument()
    expect(screen.getByRole('link', { name: 'Registrieren' })).toBeInTheDocument()
    expect(screen.queryByText('Verwaltung')).not.toBeInTheDocument()
  })

  it('zeigt eingeloggten Usern den Platzhalter statt Profilbild', () => {
    renderApp(<NavBar />, { user: makeUser() })
    expect(screen.getByTestId('avatar-placeholder')).toBeInTheDocument()
    expect(screen.getByRole('button', { name: 'Abmelden' })).toBeInTheDocument()
    expect(screen.queryByText('Verwaltung')).not.toBeInTheDocument()
  })

  it('zeigt das Profilbild, falls vorhanden', () => {
    renderApp(<NavBar />, { user: makeUser({ picture_url: '/api/pictures/a.png' }) })
    expect(screen.getByTestId('avatar-image')).toHaveAttribute('src', '/api/pictures/a.png')
  })

  it('zeigt Moderatoren die Verwaltung, aber nicht die Administration', () => {
    renderApp(<NavBar />, { user: makeUser({ role: 'moderator' }) })
    expect(screen.getByRole('button', { name: 'Verwaltung' })).toBeInTheDocument()
    expect(screen.queryByRole('button', { name: 'Administration' })).not.toBeInTheDocument()
  })

  it('zeigt Admins Verwaltung und Administration', async () => {
    renderApp(<NavBar />, { user: makeUser({ role: 'admin' }) })
    await userEvent.click(screen.getByRole('button', { name: 'Administration' }))
    expect(screen.getByRole('link', { name: 'Nutzerverwaltung' })).toBeVisible()
    expect(screen.getByRole('link', { name: 'Gelöschte Einträge' })).toBeInTheDocument()
    expect(screen.getByRole('link', { name: 'Datenexport' })).toHaveAttribute('href', '/admin/export')
  })

  it('Gast: Sprachwechsel wird im Browser gespeichert', async () => {
    const fetch = mockFetch({})
    renderApp(<NavBar />)
    await userEvent.click(screen.getByRole('button', { name: 'EN' }))
    expect(screen.getByRole('link', { name: 'Log in' })).toBeInTheDocument()
    expect(localStorage.getItem('juggertube.language')).toBe('en')
    expect(fetch).not.toHaveBeenCalled()
  })

  it('Eingeloggt: Sprachwechsel wird in User.language gespeichert', async () => {
    const fetch = mockFetch({
      'PATCH /account': (body) => ({ body: { user: makeUser(body as object) } }),
    })
    renderApp(<NavBar />, { user: makeUser() })
    await userEvent.click(screen.getByRole('button', { name: 'EN' }))
    expect(await screen.findByRole('button', { name: 'Log out' })).toBeInTheDocument()
    expect(fetch).toHaveBeenCalledWith('/api/account', expect.objectContaining({
      method: 'PATCH', body: JSON.stringify({ language: 'en' }),
    }))
  })
})
