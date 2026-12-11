import { screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { makeUser, mockFetch, renderApp } from '../test/utils'
import AccountPage from './AccountPage'

describe('AccountPage', () => {
  it('zeigt Rolle und eine noch unbestätigte neue E-Mail-Adresse', () => {
    renderApp(<AccountPage />, {
      user: makeUser({ role: 'moderator', pending_email: 'neu@example.org' }),
    })
    expect(screen.getByText('Moderator')).toBeInTheDocument()
    expect(screen.getByText(/neu@example.org ist noch nicht bestätigt/)).toBeInTheDocument()
  })

  it('verlangt das aktuelle Passwort für die E-Mail-Änderung', async () => {
    mockFetch({
      'POST /account/email': {
        status: 400,
        body: { errors: [{ code: 'wrong_password', field: 'current_password', message: 'x' }] },
      },
    })
    renderApp(<AccountPage />, { user: makeUser() })

    await userEvent.type(screen.getByLabelText('E-Mail-Adresse'), 'neu@example.org')
    await userEvent.type(screen.getAllByLabelText('Aktuelles Passwort')[0], 'falsch')
    await userEvent.click(screen.getByRole('button', { name: 'E-Mail-Adresse ändern' }))

    expect(await screen.findByText('Das Passwort ist falsch.')).toBeInTheDocument()
  })

  it('lädt ein Profilbild hoch und zeigt es an', async () => {
    mockFetch({
      'PUT /account/picture': { body: { user: makeUser({ picture_url: '/api/pictures/neu.png' }) } },
    })
    renderApp(<AccountPage />, { user: makeUser() })

    const file = new File(['x'], 'bild.png', { type: 'image/png' })
    await userEvent.upload(screen.getByLabelText('Profilbild'), file)

    expect(await screen.findByTestId('avatar-image')).toHaveAttribute('src', '/api/pictures/neu.png')
  })

  it('meldet, dass der letzte Admin sich nicht löschen kann', async () => {
    vi.spyOn(window, 'confirm').mockReturnValue(true)
    mockFetch({
      'GET /account/api-keys': { body: { items: [] } },
      'GET /account/videos?page=1': { body: { items: [], page: 1, per_page: 20, total: 0, pages: 1 } },
      'DELETE /account': {
        status: 409,
        body: { errors: [{ code: 'last_admin', message: 'x' }] },
      },
    })
    renderApp(<AccountPage />, { user: makeUser({ role: 'admin' }) })

    await userEvent.type(screen.getAllByLabelText('Aktuelles Passwort')[2], 'richtig-geheim')
    await userEvent.click(screen.getByRole('button', { name: 'Account endgültig löschen' }))

    expect(await screen.findByRole('alert')).toHaveTextContent('letzte Admin')
  })
})
