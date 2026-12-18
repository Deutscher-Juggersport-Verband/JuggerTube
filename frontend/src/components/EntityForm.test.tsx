import { screen, waitFor } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { makeUser, mockFetch, renderApp } from '../test/utils'
import EntityForm from './EntityForm'

describe('EntityForm Aliase', () => {
  it('sendet Aliase als Liste, eine pro Zeile, ohne Leerzeilen', async () => {
    const onSaved = vi.fn()
    const fetch = mockFetch({
      'POST /teams': (body) => ({ status: 201, body: { item: { id: 1, ...(body as object) } } }),
    })
    renderApp(<EntityForm kind="teams" onSaved={onSaved} />, { user: makeUser({ role: 'moderator' }) })

    await userEvent.type(screen.getByLabelText('Name *'), 'Rigor Mortis')
    await userEvent.type(screen.getByLabelText('Aliase'), ' Rigor {Enter}{Enter}RM')
    await userEvent.click(screen.getByRole('button', { name: 'Speichern' }))

    await waitFor(() => expect(onSaved).toHaveBeenCalled())
    const body = JSON.parse(fetch.mock.calls[0][1]!.body as string)
    expect(body).toEqual({ name: 'Rigor Mortis', city: null, aliases: ['Rigor', 'RM'] })
  })

  it('zeigt vorhandene Aliase zeilenweise und Fehler mit Zeilennummer', async () => {
    mockFetch({
      'PUT /tournaments/3': { status: 400, body: { errors: [
        { field: 'aliases.1', code: 'string_too_long', message: 'x', ctx: { max_length: 255 } },
      ] } },
    })
    renderApp(
      <EntityForm kind="tournaments" onSaved={() => {}} entity={{
        id: 3, name: 'DM', city: 'Berlin', start_date: '2025-06-14', end_date: '2025-06-15',
        jtr_link: null, is_deleted: false, aliases: ['Deutsche Meisterschaft', 'DM 2025'],
      }} />,
      { user: makeUser({ role: 'moderator' }) },
    )

    expect(screen.getByLabelText('Aliase')).toHaveValue('Deutsche Meisterschaft\nDM 2025')
    expect(screen.getByText(/eine pro Zeile/)).toBeInTheDocument()
    await userEvent.click(screen.getByRole('button', { name: 'Speichern' }))
    expect(await screen.findByText(/^Zeile 2:/)).toBeInTheDocument()
  })

  it('Kanäle haben kein Aliasfeld', () => {
    renderApp(<EntityForm kind="channels" onSaved={() => {}} />, { user: makeUser({ role: 'moderator' }) })
    expect(screen.queryByLabelText('Aliase')).not.toBeInTheDocument()
  })
})

describe('EntityForm Kanal: täglich importieren', () => {
  const LINK = 'https://www.youtube.com/channel/UC1EXd2J8aqwiKC64yvIMKGQ'

  it('zeigt den Schalter mit dem gespeicherten Wert und sendet ihn als Wahrheitswert', async () => {
    const onSaved = vi.fn()
    const fetch = mockFetch({
      'PUT /channels/7': (body) => ({ body: { item: { id: 7, is_deleted: false, ...(body as object) } } }),
    })
    renderApp(
      <EntityForm kind="channels" onSaved={onSaved}
        entity={{ id: 7, name: 'Watch JUGGER', channel_link: LINK, auto_import: false, is_deleted: false }} />,
      { user: makeUser({ role: 'moderator' }) },
    )

    const toggle = screen.getByRole('switch', { name: 'Täglich importieren' })
    expect(toggle).not.toBeChecked()
    expect(screen.getByText(/jeden Morgen automatisch importiert/)).toBeInTheDocument()
    await userEvent.click(toggle)
    await userEvent.click(screen.getByRole('button', { name: 'Speichern' }))

    await waitFor(() => expect(onSaved).toHaveBeenCalled())
    const body = JSON.parse(fetch.mock.calls[0][1]!.body as string)
    expect(body).toEqual({ name: 'Watch JUGGER', channel_link: LINK, auto_import: true })
  })

  it('sendet false, wenn der Schalter aus ist, und zeigt den Fehler beim Schalter', async () => {
    const fetch = mockFetch({
      'POST /channels': { status: 400, body: { errors: [{ field: 'auto_import', code: 'value_error', message: 'x' }] } },
    })
    renderApp(<EntityForm kind="channels" onSaved={() => {}} />, { user: makeUser({ role: 'moderator' }) })

    await userEvent.type(screen.getByLabelText('Name *'), 'Jugger TV')
    await userEvent.type(screen.getByLabelText('Link zum Kanal *'), 'https://www.youtube.com/@juggertv')
    await userEvent.click(screen.getByRole('button', { name: 'Speichern' }))

    await waitFor(() => expect(fetch).toHaveBeenCalled())
    expect(JSON.parse(fetch.mock.calls[0][1]!.body as string).auto_import).toBe(false)
    expect(await screen.findByText(/geht nur mit einem Link der Form/)).toBeInTheDocument()
    expect(screen.getByRole('switch', { name: 'Täglich importieren' })).toHaveAttribute('aria-invalid', 'true')
  })
})
