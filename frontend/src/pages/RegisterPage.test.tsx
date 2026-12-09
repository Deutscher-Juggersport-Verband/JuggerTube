import { screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { mockFetch, renderApp } from '../test/utils'
import RegisterPage from './RegisterPage'

async function fill() {
  await userEvent.type(screen.getByLabelText('Benutzername'), 'anna')
  await userEvent.type(screen.getByLabelText('E-Mail-Adresse'), 'anna@example.org')
  await userEvent.type(screen.getByLabelText('Passwort'), 'langes-passwort')
  await userEvent.type(screen.getByLabelText('Passwort wiederholen'), 'langes-passwort')
  await userEvent.click(screen.getByRole('button', { name: 'Registrieren' }))
}

describe('RegisterPage', () => {
  it('registriert mit der aktiven Sprache und zeigt den Hinweis zur Bestätigung', async () => {
    const fetch = mockFetch({ 'POST /auth/register': { status: 201, body: {} } })
    renderApp(<RegisterPage />, { route: '/register' })

    await fill()

    expect(await screen.findByRole('status')).toHaveTextContent('Bitte bestätige deine E-Mail-Adresse')
    const body = JSON.parse(fetch.mock.calls[0][1]!.body as string)
    expect(body).toMatchObject({ username: 'anna', language: 'de' })
  })

  it('zeigt Feldfehler übersetzt an', async () => {
    mockFetch({
      'POST /auth/register': {
        status: 409,
        body: {
          errors: [
            { code: 'taken', field: 'username', message: 'x' },
            { code: 'value_error', field: 'password_confirm', message: 'x' },
            { code: 'string_too_short', field: 'password', message: 'x', ctx: { min_length: 10 } },
          ],
        },
      },
    })
    renderApp(<RegisterPage />, { route: '/register' })

    await fill()

    expect(await screen.findByText('Ist bereits vergeben.')).toBeInTheDocument()
    expect(screen.getByText('Die Passwörter stimmen nicht überein.')).toBeInTheDocument()
    expect(screen.getByText('Zu kurz (mindestens 10 Zeichen).')).toBeInTheDocument()
  })
})
