import { screen, waitFor } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { makeUser, mockFetch, renderApp } from '../test/utils'
import UsersPage from './UsersPage'

const account = (id: number, username: string, role: string, extra = {}) => ({
  id, username, email: `${username}@example.org`, name: null, role, verified: true,
  created_at: '2026-01-02T10:00:00Z', is_deleted: false, api_key_count: 0, ...extra,
})
const list = (items: unknown[]) => ({ body: { items, page: 1, per_page: 20, total: items.length, pages: 1 } })
const me = makeUser({ id: 1, username: 'chefin', role: 'admin' })

describe('UsersPage', () => {
  it('zeigt Konten, kennzeichnet unbestätigte und sperrt andere Admins', async () => {
    mockFetch({ 'GET /admin/users?page=1': list([
      account(1, 'chefin', 'admin'), account(2, 'zweite', 'admin'), account(3, 'neu', 'user', { verified: false }),
    ]) })
    renderApp(<UsersPage />, { route: '/admin/users', user: me })

    expect(await screen.findByText('neu@example.org')).toBeInTheDocument()
    expect(screen.getByText('unbestätigt')).toBeInTheDocument()
    expect(screen.getByRole('combobox', { name: 'Rolle von zweite' })).toBeDisabled()
    expect(screen.getByRole('combobox', { name: 'Rolle von chefin' })).toBeEnabled()
    expect(screen.getByRole('combobox', { name: 'Rolle von neu' })).toHaveValue('user')
    expect(screen.getByRole('button', { name: 'neu löschen' })).toBeInTheDocument()
    expect(screen.queryByRole('button', { name: 'zweite löschen' })).not.toBeInTheDocument()
    expect(screen.queryByRole('button', { name: 'chefin löschen' })).not.toBeInTheDocument()
  })

  it('löscht ein Konto nach Bestätigung und lädt die Liste neu', async () => {
    const confirm = vi.spyOn(window, 'confirm').mockReturnValue(true)
    let items = [account(1, 'chefin', 'admin'), account(3, 'neu', 'moderator')]
    const fetch = mockFetch({
      'GET /admin/users?page=1': () => list(items),
      'DELETE /admin/users/3': () => { items = items.filter((u) => u.id !== 3); return { status: 204 } },
    })
    renderApp(<UsersPage />, { route: '/admin/users', user: me })

    await userEvent.click(await screen.findByRole('button', { name: 'neu löschen' }))
    expect(confirm).toHaveBeenCalledWith(expect.stringContaining('Konto „neu“ wirklich löschen?'))
    expect(await screen.findByRole('status')).toHaveTextContent('Das Konto „neu“ wurde gelöscht.')
    expect(fetch).toHaveBeenCalledWith('/api/admin/users/3', expect.objectContaining({ method: 'DELETE' }))
    await waitFor(() => expect(screen.queryByText('neu@example.org')).not.toBeInTheDocument())
  })

  it('löscht nichts, wenn die Bestätigung abgebrochen wird', async () => {
    vi.spyOn(window, 'confirm').mockReturnValue(false)
    const fetch = mockFetch({ 'GET /admin/users?page=1': list([account(3, 'neu', 'user')]) })
    renderApp(<UsersPage />, { route: '/admin/users', user: me })

    await userEvent.click(await screen.findByRole('button', { name: 'neu löschen' }))
    expect(fetch).not.toHaveBeenCalledWith('/api/admin/users/3', expect.anything())
    expect(screen.queryByRole('status')).not.toBeInTheDocument()
  })

  it('zeigt die Fehlermeldung, wenn das Löschen abgelehnt wird', async () => {
    vi.spyOn(window, 'confirm').mockReturnValue(true)
    mockFetch({
      'GET /admin/users?page=1': list([account(3, 'neu', 'user')]),
      'DELETE /admin/users/3': { status: 403, body: { errors: [{ code: 'admin_protected', message: 'x' }] } },
    })
    renderApp(<UsersPage />, { route: '/admin/users', user: me })

    await userEvent.click(await screen.findByRole('button', { name: 'neu löschen' }))
    expect(await screen.findByRole('alert')).toHaveTextContent('Andere Admins sind geschützt')
  })

  it('ändert eine Rolle und meldet Erfolg', async () => {
    let role = 'user'
    const fetch = mockFetch({
      'GET /admin/users?page=1': () => list([account(3, 'neu', role)]),
      'PUT /admin/users/3/role': (body) => {
        role = (body as { role: string }).role
        return { body: { user: account(3, 'neu', role) } }
      },
    })
    renderApp(<UsersPage />, { route: '/admin/users', user: me })

    await userEvent.selectOptions(await screen.findByRole('combobox', { name: 'Rolle von neu' }), 'moderator')
    expect(await screen.findByRole('status')).toHaveTextContent('neu hat jetzt die Rolle Moderator.')
    expect(fetch).toHaveBeenCalledWith('/api/admin/users/3/role', expect.objectContaining({ body: '{"role":"moderator"}' }))
  })

  it('meldet, wenn der letzte Admin sich die Rolle entziehen will', async () => {
    vi.spyOn(window, 'confirm').mockReturnValue(true)
    mockFetch({
      'GET /admin/users?page=1': list([account(1, 'chefin', 'admin')]),
      'PUT /admin/users/1/role': { status: 409, body: { errors: [{ code: 'last_admin', message: 'x' }] } },
    })
    renderApp(<UsersPage />, { route: '/admin/users', user: me })

    await userEvent.selectOptions(await screen.findByRole('combobox', { name: 'Rolle von chefin' }), 'user')
    expect(await screen.findByRole('alert')).toHaveTextContent('mindestens einen Admin')
  })

  it('leitet nach dem Abgeben der eigenen Admin-Rolle zur Startseite', async () => {
    vi.spyOn(window, 'confirm').mockReturnValue(true)
    mockFetch({
      'GET /admin/users?page=1': list([account(1, 'chefin', 'admin')]),
      'PUT /admin/users/1/role': { body: { user: account(1, 'chefin', 'moderator') } },
    })
    renderApp(<UsersPage />, { route: '/admin/users', user: me })

    await userEvent.selectOptions(await screen.findByRole('combobox', { name: 'Rolle von chefin' }), 'moderator')
    await waitFor(() => expect(screen.getByTestId('location')).toHaveTextContent(/^\/$/))
  })

  it('zeigt die API-Keys einer Person im Dialog mit Schalter', async () => {
    let autoApprove = false
    mockFetch({
      'GET /admin/users?page=1': list([account(2, 'mod', 'moderator', { api_key_count: 1 }), account(3, 'neu', 'user')]),
      'GET /admin/users/2/api-keys': () => ({ body: { items: [{ id: 5, name: 'Scraper', auto_approve: autoApprove, created_at: '2026-12-01T10:00:00Z', last_used_at: null, revoked_at: null }] } }),
      'PATCH /admin/api-keys/5': () => { autoApprove = true; return { body: {} } },
    })
    renderApp(<UsersPage />, { route: '/admin/users', user: me })

    expect(await screen.findByRole('button', { name: '1 Key' })).toBeInTheDocument()
    expect(screen.getAllByRole('row')).toHaveLength(3)
    expect(screen.queryByRole('button', { name: '0 Keys' })).not.toBeInTheDocument() // USER ohne Keys
    await userEvent.click(screen.getByRole('button', { name: '1 Key' }))

    const dialog = await screen.findByRole('dialog', { name: 'API-Keys von mod' })
    expect(dialog).toHaveTextContent('Scraper')
    const toggle = await screen.findByRole('switch', { name: 'Import direkt freigeben für Scraper' })
    await userEvent.click(toggle)
    await waitFor(() => expect(toggle).toBeChecked())
  })
})
