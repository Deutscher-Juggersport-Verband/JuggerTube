import { screen, waitFor } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { makeUser, mockFetch, renderApp } from '../test/utils'
import ReviewPage from './ReviewPage'

const video = (id: number, name: string) => ({
  id, name, category: 'match', video_link: `https://youtu.be/${id}`, upload_date: '2025-01-01',
  channel: { id: 1, name: 'Jugger TV' }, uploader: null, created_at: '2025-01-02T10:00:00Z',
  reviewed_at: '2025-01-03T10:00:00Z', reviewed_by: { id: 1, username: 'mod' },
})

describe('ReviewPage', () => {
  it('Pending: freigeben lädt die Liste neu; Seite aus der URL', async () => {
    let items = [video(1, 'Finale'), video(2, 'Halbfinale')]
    const fetch = mockFetch({
      'GET /videos/review?status=pending&page=2': () => ({ body: { items, page: 2, per_page: 20, total: 22, pages: 2 } }),
      'POST /videos/1/approve': () => { items = items.slice(1); return { body: {} } },
    })
    renderApp(<ReviewPage status="pending" />, { route: '/pending?page=2', user: makeUser({ role: 'moderator' }) })

    expect(await screen.findByText('Finale')).toBeInTheDocument()
    expect(screen.getAllByText('anonym')).toHaveLength(2)
    await userEvent.click(screen.getAllByRole('button', { name: 'Freigeben' })[0])

    await waitFor(() => expect(screen.queryByText('Finale')).not.toBeInTheDocument())
    expect(fetch).toHaveBeenCalledWith('/api/videos/1/approve', expect.objectContaining({ method: 'POST' }))
    expect(screen.getByRole('button', { name: '2' })).toHaveAttribute('aria-current', 'page')
  })

  it('Declined: nur Freigeben, kein Ablehnen', async () => {
    mockFetch({
      'GET /videos/review?status=declined&page=1': { body: { items: [video(3, 'Abgelehnt')], page: 1, per_page: 20, total: 1, pages: 1 } },
    })
    renderApp(<ReviewPage status="declined" />, { route: '/declined', user: makeUser({ role: 'moderator' }) })
    expect(await screen.findByText('Abgelehnt')).toBeInTheDocument()
    expect(screen.getByRole('button', { name: 'Freigeben' })).toBeInTheDocument()
    expect(screen.queryByRole('button', { name: 'Ablehnen' })).not.toBeInTheDocument()
  })
})
