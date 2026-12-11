import { screen, waitFor } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { makeUser, mockFetch, renderApp } from '../test/utils'
import ApiKeysSection from './ApiKeysSection'

const key = (id: number, name: string, extra = {}) => ({
  id, name, auto_approve: false, created_at: '2026-12-01T10:00:00Z', last_used_at: null, revoked_at: null, ...extra,
})

describe('ApiKeysSection', () => {
  it('erzeugt einen Key und zeigt ihn genau einmal an', async () => {
    let keys = [key(1, 'Alt', { revoked_at: '2026-12-02T10:00:00Z' })]
    const fetch = mockFetch({
      'GET /account/api-keys': () => ({ body: { items: keys } }),
      'POST /account/api-keys': (body) => {
        const created = key(2, (body as { name: string }).name)
        keys = [created, ...keys]
        return { status: 201, body: { item: created, key: 'jt_geheim123' } }
      },
    })
    renderApp(<ApiKeysSection />, { user: makeUser({ role: 'moderator' }) })

    expect(await screen.findByText('widerrufen')).toBeInTheDocument()
    expect(screen.queryByRole('button', { name: 'Widerrufen' })).not.toBeInTheDocument()
    expect(screen.queryByRole('switch')).not.toBeInTheDocument() // MODERATOR: kein auto_approve
    expect(screen.getByRole('link', { name: 'API-Dokumentation' })).toHaveAttribute('href', '/api/docs/swagger/')

    await userEvent.type(screen.getByLabelText('Bezeichnung'), 'Scraper')
    await userEvent.click(screen.getByRole('button', { name: 'Key erzeugen' }))

    expect(await screen.findByLabelText('Neuer API-Key')).toHaveValue('jt_geheim123')
    expect(screen.getByRole('status')).toHaveTextContent('wird nur jetzt angezeigt')
    expect(await screen.findByRole('cell', { name: 'Scraper' })).toBeInTheDocument()
    expect(fetch).toHaveBeenCalledWith('/api/account/api-keys', expect.objectContaining({ body: '{"name":"Scraper"}' }))
  })

  it('widerruft nach Rückfrage', async () => {
    vi.spyOn(window, 'confirm').mockReturnValue(true)
    let keys = [key(1, 'Skript')]
    mockFetch({
      'GET /account/api-keys': () => ({ body: { items: keys } }),
      'DELETE /account/api-keys/1': () => {
        keys = [key(1, 'Skript', { revoked_at: '2026-12-03T10:00:00Z' })]
        return { body: { item: keys[0] } }
      },
    })
    renderApp(<ApiKeysSection />, { user: makeUser({ role: 'moderator' }) })

    await userEvent.click(await screen.findByRole('button', { name: 'Widerrufen' }))
    expect(await screen.findByText('widerrufen')).toBeInTheDocument()
  })

  it('ADMIN schaltet auto_approve für eigene Keys', async () => {
    let keys = [key(1, 'Import')]
    const fetch = mockFetch({
      'GET /account/api-keys': () => ({ body: { items: keys } }),
      'PATCH /admin/api-keys/1': (body) => {
        keys = [key(1, 'Import', body as object)]
        return { body: { item: keys[0] } }
      },
    })
    renderApp(<ApiKeysSection />, { user: makeUser({ role: 'admin' }) })

    const toggle = await screen.findByRole('switch', { name: 'Import direkt freigeben für Import' })
    await userEvent.click(toggle)
    await waitFor(() => expect(toggle).toBeChecked())
    expect(fetch).toHaveBeenCalledWith('/api/admin/api-keys/1', expect.objectContaining({ body: '{"auto_approve":true}' }))
  })
})
