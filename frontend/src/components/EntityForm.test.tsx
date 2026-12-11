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
