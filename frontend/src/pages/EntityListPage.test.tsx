import { screen, waitFor } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { makeUser, mockFetch, renderApp } from '../test/utils'
import EntityListPage from './EntityListPage'

describe('EntityListPage', () => {
  it('zeigt Spalten, Paginierung und löscht nach Rückfrage', async () => {
    vi.spyOn(window, 'confirm').mockReturnValue(true)
    let items = [{ id: 1, name: 'DM', city: 'Berlin', start_date: '2025-06-14', end_date: '2025-06-15', jtr_link: null, is_deleted: false }]
    const fetch = mockFetch({
      'GET /tournaments?page=1': () => ({ body: { items, page: 1, per_page: 20, total: items.length, pages: 3 } }),
      'DELETE /tournaments/1': () => { items = []; return { status: 204 } },
    })
    renderApp(<EntityListPage kind="tournaments" />, { route: '/tournaments', user: makeUser({ role: 'moderator' }) })

    expect(await screen.findByRole('cell', { name: 'DM' })).toBeInTheDocument()
    expect(screen.getByRole('columnheader', { name: 'Beginn' })).toBeInTheDocument()
    expect(screen.getByRole('link', { name: 'Bearbeiten' })).toHaveAttribute('href', '/tournaments/1/edit')
    expect(screen.getByRole('navigation', { name: 'Seiten' })).toBeInTheDocument()

    await userEvent.click(screen.getByRole('button', { name: 'Löschen' }))
    await waitFor(() => expect(screen.getByText('Noch keine Einträge.')).toBeInTheDocument())
    expect(fetch).toHaveBeenCalledWith('/api/tournaments/1', expect.objectContaining({ method: 'DELETE' }))
  })

  it('zeigt bei Kanälen, ob täglich importiert wird', async () => {
    const link = (id: string) => `https://www.youtube.com/channel/${id}`
    mockFetch({
      'GET /channels?page=1': { body: { items: [
        { id: 1, name: 'Jugger Basel', channel_link: link('UCvdd5RoFdmzJhBTeesXZ6og'), auto_import: true, is_deleted: false },
        { id: 2, name: 'Jugger Bonn', channel_link: link('UC3JG4yWBV231GEiEx39CTSQ'), auto_import: false, is_deleted: false },
      ], page: 1, per_page: 20, total: 2, pages: 1 } },
    })
    renderApp(<EntityListPage kind="channels" />, { route: '/channels', user: makeUser({ role: 'moderator' }) })

    expect(await screen.findByRole('cell', { name: 'Jugger Basel' })).toBeInTheDocument()
    expect(screen.getByRole('columnheader', { name: 'Täglich importieren' })).toBeInTheDocument()
    const rows = screen.getAllByRole('row')
    expect(rows[1]).toHaveTextContent('Ja')
    expect(rows[2]).toHaveTextContent('–')
  })

  it('sucht nach Name und Aliasen, Suche steht in der URL', async () => {
    const team = { id: 2, name: 'Rigor Mortis', city: null, is_deleted: false, aliases: ['Totenstarre'] }
    const page = (items: unknown[]) => ({ body: { items, page: 1, per_page: 20, total: items.length, pages: 1 } })
    const fetch = mockFetch({
      'GET /teams?page=1': () => page([]),
      'GET /teams?page=1&q=toten': () => page([team]),
      'GET /teams?page=1&q=toten&aliases=0': () => page([]),
    })
    renderApp(<EntityListPage kind="teams" />, { route: '/teams', user: makeUser({ role: 'moderator' }) })

    await userEvent.type(await screen.findByLabelText('Suche nach Name'), 'toten')
    await userEvent.click(screen.getByRole('button', { name: 'Suchen' }))
    expect(await screen.findByRole('cell', { name: /Rigor Mortis/ })).toBeInTheDocument()
    expect(screen.getByText('Gefunden über Alias „Totenstarre“')).toBeInTheDocument()

    await userEvent.click(screen.getByLabelText('Auch Aliase durchsuchen'))
    expect(await screen.findByText('Keine Einträge gefunden.')).toBeInTheDocument()
    expect(fetch).toHaveBeenCalledWith('/api/teams?page=1&q=toten&aliases=0', expect.anything())
  })
})
