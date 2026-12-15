import { screen, waitFor } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { mockFetch, renderApp } from '../test/utils'
import HomePage from './HomePage'

const video = (id: number, name: string, link = `https://youtu.be/abcdef${id}`) => ({
  id, name, category: 'match', video_link: link, upload_date: '2025-01-01', date_of_recording: null,
  channel: { id: 1, name: 'Jugger TV' }, tournament: { id: 1, name: 'DM' },
  team_one: { id: 1, name: 'Pink Pain' }, team_two: { id: 2, name: 'Rigor Mortis' },
})
const page = (items: unknown[], extra = {}) => ({ body: { items, page: 1, per_page: 20, total: items.length, pages: 1, ...extra } })
const CHANNELS = { 'GET /channels/options': { body: { items: [{ id: 7, name: 'Jugger Berlin', channel_link: 'x', is_deleted: false }] } } }

const location = () => screen.getByTestId('location').textContent

describe('HomePage', () => {
  it('zeigt Videos als Karten mit Vorschaubild bzw. Platzhalter', async () => {
    mockFetch({ ...CHANNELS, 'GET /videos': page([video(1, 'Finale'), video(2, 'Bericht', 'https://vimeo.com/1')]) })
    renderApp(<HomePage />, { consent: true })

    expect(await screen.findByRole('link', { name: 'Finale' })).toHaveAttribute('href', '/videos/1')
    expect(screen.getByText('2 Videos')).toBeInTheDocument()
    expect(screen.getAllByText('Pink Pain – Rigor Mortis')).toHaveLength(2)
    expect(document.querySelectorAll('img[src*="i.ytimg.com/vi/abcdef1/"]')).toHaveLength(1)
    expect(screen.getByText('Keine Vorschau')).toBeInTheDocument()
  })

  it('lädt ohne Einwilligung keine Vorschaubilder von YouTube', async () => {
    mockFetch({ ...CHANNELS, 'GET /videos': page([video(1, 'Finale')]) })
    renderApp(<HomePage />)

    expect(await screen.findByRole('link', { name: 'Finale' })).toBeInTheDocument()
    expect(document.querySelector('img[src*="ytimg"]')).toBeNull()
    expect(screen.getByText('Vorschau ausgeblendet')).toBeInTheDocument()
  })

  it('übernimmt Filter, Sortierung und Seite aus der URL', async () => {
    const fetch = mockFetch({
      ...CHANNELS,
      'GET /videos?name=fin&channel_id=7&sort=name_asc&page=2': page([video(1, 'Finale')], { page: 2, pages: 3, total: 41 }),
    })
    renderApp(<HomePage />, { route: '/?name=fin&channel_id=7&sort=name_asc&page=2' })

    expect(await screen.findByText('Finale')).toBeInTheDocument()
    expect(fetch).toHaveBeenCalledWith('/api/videos?name=fin&channel_id=7&sort=name_asc&page=2', expect.anything())
    expect(screen.getByLabelText('Titel')).toHaveValue('fin')
    expect(screen.getByLabelText('Sortierung')).toHaveValue('name_asc')
    await waitFor(() => expect(screen.getByRole('combobox', { name: 'Kanal' })).toHaveValue('Jugger Berlin'))
    expect(screen.getByRole('button', { name: '2' })).toHaveAttribute('aria-current', 'page')
  })

  it('schreibt Suche und Filter in die URL und springt auf Seite 1', async () => {
    mockFetch({
      ...CHANNELS,
      'GET /videos?page=3': page([], { page: 3 }),
      'GET /videos?team=pink': page([video(1, 'Finale')]),
      'GET /videos?team=pink&category=match': page([video(1, 'Finale')]),
      'GET /videos?team=pink&category=match&sort=recorded_desc': page([video(1, 'Finale')]),
      'GET /videos': page([]),
    })
    renderApp(<HomePage />, { route: '/?page=3' })

    await userEvent.type(screen.getByLabelText('Team'), 'pink{Enter}')
    await waitFor(() => expect(location()).toBe('/?team=pink'))
    await userEvent.selectOptions(screen.getByLabelText('Kategorie'), 'match')
    await waitFor(() => expect(location()).toBe('/?team=pink&category=match'))
    await userEvent.selectOptions(screen.getByLabelText('Sortierung'), 'recorded_desc')
    await waitFor(() => expect(location()).toBe('/?team=pink&category=match&sort=recorded_desc'))

    await userEvent.click(screen.getByRole('button', { name: 'Filter zurücksetzen' }))
    await waitFor(() => expect(location()).toBe('/?sort=recorded_desc'))
  })

  it('meldet leere Ergebnisse', async () => {
    mockFetch({ ...CHANNELS, 'GET /videos?name=xyz': page([]) })
    renderApp(<HomePage />, { route: '/?name=xyz' })
    expect(await screen.findByText('Keine Videos gefunden.')).toBeInTheDocument()
  })
})
