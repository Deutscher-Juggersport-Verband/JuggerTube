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
const CHANNELS = {
  'GET /channels/options': { body: { items: [{ id: 7, name: 'Jugger Berlin', channel_link: 'x', is_deleted: false }] } },
  'GET /teams/options': { body: { items: [
    { id: 1, name: 'Pink Pain', city: null, is_deleted: false, aliases: ['PP'] },
    { id: 2, name: 'Rigor Mortis', city: null, is_deleted: false, aliases: [] },
  ] } },
  'GET /tournaments/options': { body: { items: [
    { id: 3, name: 'DM', city: 'Berlin', start_date: '2025-05-01', end_date: '2025-05-02', jtr_link: null,
      is_deleted: false, aliases: ['Deutsche Meisterschaft'] },
  ] } },
}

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
      'GET /videos?name=fin&team_id=2&tournament_id=3&channel_id=7&sort=name_asc&page=2':
        page([video(1, 'Finale')], { page: 2, pages: 3, total: 41 }),
    })
    renderApp(<HomePage />, { route: '/?name=fin&channel_id=7&team_id=2&tournament_id=3&sort=name_asc&page=2' })

    expect(await screen.findByText('Finale')).toBeInTheDocument()
    expect(fetch).toHaveBeenCalledWith(
      '/api/videos?name=fin&team_id=2&tournament_id=3&channel_id=7&sort=name_asc&page=2', expect.anything(),
    )
    expect(screen.getByLabelText('Titel')).toHaveValue('fin')
    expect(screen.getByLabelText('Sortierung')).toHaveValue('name_asc')
    await waitFor(() => expect(screen.getByRole('combobox', { name: 'Kanal' })).toHaveValue('Jugger Berlin'))
    await waitFor(() => expect(screen.getByRole('combobox', { name: 'Team' })).toHaveValue('Rigor Mortis'))
    await waitFor(() => expect(screen.getByRole('combobox', { name: 'Turnier' })).toHaveValue('DM (01.05.2025)'))
    expect(screen.getByRole('button', { name: '2' })).toHaveAttribute('aria-current', 'page')
  })

  it('schreibt Suche und Filter in die URL und springt auf Seite 1', async () => {
    mockFetch({
      ...CHANNELS,
      'GET /videos?page=3': page([], { page: 3 }),
      'GET /videos?name=fin': page([video(1, 'Finale')]),
      'GET /videos?name=fin&team_id=1': page([video(1, 'Finale')]),
      'GET /videos?name=fin&team_id=1&category=match': page([video(1, 'Finale')]),
      'GET /videos?name=fin&team_id=1&category=match&sort=recorded_desc': page([video(1, 'Finale')]),
      'GET /videos': page([]),
    })
    renderApp(<HomePage />, { route: '/?page=3' })

    await userEvent.type(screen.getByLabelText('Titel'), 'fin{Enter}')
    await waitFor(() => expect(location()).toBe('/?name=fin'))
    await userEvent.click(await screen.findByRole('combobox', { name: 'Team' }))
    await userEvent.click(await screen.findByRole('option', { name: 'Pink Pain' }))
    await waitFor(() => expect(location()).toBe('/?name=fin&team_id=1'))
    await userEvent.selectOptions(screen.getByLabelText('Kategorie'), 'match')
    await waitFor(() => expect(location()).toBe('/?name=fin&team_id=1&category=match'))
    await userEvent.selectOptions(screen.getByLabelText('Sortierung'), 'recorded_desc')
    await waitFor(() => expect(location()).toBe('/?name=fin&team_id=1&category=match&sort=recorded_desc'))

    await userEvent.click(screen.getByRole('button', { name: 'Filter zurücksetzen' }))
    await waitFor(() => expect(location()).toBe('/?sort=recorded_desc'))
  })

  it('findet Teams und Turniere in der Auswahlliste auch über Aliase', async () => {
    mockFetch({
      ...CHANNELS,
      'GET /videos': page([]),
      'GET /videos?tournament_id=3': page([video(1, 'Finale')]),
    })
    renderApp(<HomePage />)

    await userEvent.type(await screen.findByRole('combobox', { name: 'Team' }), 'pp')
    expect(await screen.findByRole('option', { name: 'Pink Pain' })).toBeInTheDocument()
    expect(screen.queryByRole('option', { name: 'Rigor Mortis' })).not.toBeInTheDocument()

    await userEvent.type(screen.getByRole('combobox', { name: 'Turnier' }), 'meisterschaft')
    await userEvent.click(await screen.findByRole('option', { name: 'DM (01.05.2025)' }))
    await waitFor(() => expect(location()).toBe('/?tournament_id=3'))
  })

  it('meldet leere Ergebnisse', async () => {
    mockFetch({ ...CHANNELS, 'GET /videos?name=xyz': page([]) })
    renderApp(<HomePage />, { route: '/?name=xyz' })
    expect(await screen.findByText('Keine Videos gefunden.')).toBeInTheDocument()
  })
})
