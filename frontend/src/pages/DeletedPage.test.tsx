import { screen, waitFor } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { makeUser, mockFetch, renderApp } from '../test/utils'
import DeletedPage from './DeletedPage'

const list = (items: unknown[], extra = {}) => ({ body: { items, page: 1, per_page: 20, total: items.length, pages: 1, ...extra } })
const admin = makeUser({ role: 'admin' })

describe('DeletedPage', () => {
  it('wechselt Tabs über die URL und stellt wieder her', async () => {
    let teams = [{ id: 4, name: 'Aufgelöst', city: 'Kassel', is_deleted: true }]
    mockFetch({
      'GET /admin/deleted/videos?page=1': list([]),
      'GET /admin/deleted/teams?page=1': () => list(teams),
      'POST /admin/deleted/teams/4/restore': () => { teams = []; return { body: {} } },
    })
    renderApp(<DeletedPage />, { route: '/admin/deleted', user: admin })

    expect(await screen.findByText('Keine gelöschten Einträge.')).toBeInTheDocument()
    expect(screen.getByRole('tab', { name: 'Videos' })).toHaveAttribute('aria-selected', 'true')

    await userEvent.click(screen.getByRole('tab', { name: 'Teams' }))
    expect(screen.getByTestId('location')).toHaveTextContent('/admin/deleted?type=teams')
    expect(await screen.findByText('Kassel')).toBeInTheDocument()

    await userEvent.click(screen.getByRole('button', { name: 'Wiederherstellen' }))
    expect(await screen.findByRole('status')).toHaveTextContent('„Aufgelöst“ wurde wiederhergestellt.')
    await waitFor(() => expect(screen.queryByText('Kassel')).not.toBeInTheDocument())
  })

  it('meldet Eindeutigkeitskonflikte mit Feld', async () => {
    mockFetch({
      'GET /admin/deleted/tournaments?page=2': list(
        [{ id: 1, name: 'DM', city: 'Berlin', start_date: '2025-06-14', end_date: '2025-06-15', jtr_link: null, is_deleted: true }],
        { page: 2, pages: 2 },
      ),
      'POST /admin/deleted/tournaments/1/restore': { status: 409, body: { errors: [
        { code: 'taken', field: 'name', message: 'x' }, { code: 'taken', field: 'start_date', message: 'x' },
      ] } },
    })
    renderApp(<DeletedPage />, { route: '/admin/deleted?type=tournaments&page=2', user: admin })

    await userEvent.click(await screen.findByRole('button', { name: 'Wiederherstellen' }))
    expect(await screen.findByRole('alert')).toHaveTextContent(
      '„DM“ kann nicht wiederhergestellt werden: Name, Beginn ist bereits bei einem anderen Eintrag vergeben.',
    )
    expect(screen.getByText('DM')).toBeInTheDocument()
  })

  it('zeigt gelöschte Nutzerkonten', async () => {
    mockFetch({ 'GET /admin/deleted/users?page=1': list([
      { id: 9, username: 'weg', email: 'weg@example.org', name: null, role: 'user', verified: true, created_at: '2026-01-01T00:00:00Z', is_deleted: true },
    ]) })
    renderApp(<DeletedPage />, { route: '/admin/deleted?type=users', user: admin })
    expect(await screen.findByText('weg@example.org')).toBeInTheDocument()
    expect(screen.getByText('Nutzer')).toBeInTheDocument()
  })
})
