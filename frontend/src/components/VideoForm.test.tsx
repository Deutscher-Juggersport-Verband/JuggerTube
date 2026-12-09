import { screen, waitFor } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { makeUser, mockFetch, renderApp } from '../test/utils'
import VideoForm from './VideoForm'

const OPTIONS = {
  'GET /channels/options': { body: { items: [{ id: 1, name: 'Jugger TV', channel_link: 'https://y.t/@a', is_deleted: false }] } },
  'GET /teams/options': { body: { items: [
    { id: 1, name: 'Pink Pain', city: null, is_deleted: false },
    { id: 2, name: 'Rigor Mortis', city: null, is_deleted: false },
  ] } },
  'GET /tournaments/options': { body: { items: [
    { id: 1, name: 'DM', city: 'Berlin', start_date: '2025-06-14', end_date: '2025-06-15', jtr_link: null, is_deleted: false },
  ] } },
}

async function chooseCategory(value: string) {
  await userEvent.selectOptions(screen.getByLabelText('Kategorie *'), value)
}

describe('VideoForm', () => {
  it('zeigt Felder je nach Kategorie', async () => {
    mockFetch(OPTIONS)
    renderApp(<VideoForm onSaved={() => {}} />)

    expect(screen.queryByLabelText('Spielsystem *')).not.toBeInTheDocument()
    await chooseCategory('match')
    expect(screen.getByLabelText('Spielsystem *')).toBeInTheDocument()
    expect(screen.getByRole('combobox', { name: /Turnier/ })).toBeInTheDocument()
    expect(screen.getByRole('combobox', { name: /Team 1/ })).toBeInTheDocument()

    await chooseCategory('reports')
    expect(screen.getByLabelText('Thema *')).toBeInTheDocument()
    expect(screen.queryByLabelText('Spielsystem *')).not.toBeInTheDocument()

    await chooseCategory('sparbuilding')
    expect(screen.getByLabelText('Pompfe *')).toBeInTheDocument()

    await chooseCategory('awards')
    expect(screen.getByRole('combobox', { name: /Turnier/ })).toBeInTheDocument()
    expect(screen.queryByRole('combobox', { name: /Team 1/ })).not.toBeInTheDocument()
  })

  it('zeigt Gästen den Hinweis auf fehlende Einträge statt „anlegen“', async () => {
    mockFetch(OPTIONS)
    renderApp(<VideoForm onSaved={() => {}} />)
    expect(screen.getAllByText(/kann das Video noch nicht eingereicht werden/)).toHaveLength(1)
    expect(screen.queryByRole('button', { name: /Kanal anlegen/ })).not.toBeInTheDocument()
  })

  it('lässt Moderatoren fehlende Einträge im Dialog anlegen und wählt sie aus', async () => {
    let teams = OPTIONS['GET /teams/options'].body.items
    mockFetch({
      ...OPTIONS,
      'GET /teams/options': () => ({ body: { items: teams } }),
      'POST /teams': (body) => {
        const team = { id: 3, name: (body as { name: string }).name, city: null, is_deleted: false }
        teams = [...teams, team]
        return { status: 201, body: { item: team } }
      },
    })
    renderApp(<VideoForm onSaved={() => {}} />, { user: makeUser({ role: 'moderator' }) })
    await chooseCategory('match')

    await userEvent.click(screen.getAllByRole('button', { name: '+ Team anlegen' })[0])
    const dialog = screen.getByRole('dialog', { name: 'Team anlegen' })
    await userEvent.type(dialog.querySelector('input[name=name]')!, 'Neues Team')
    await userEvent.click(screen.getByRole('button', { name: 'Speichern' }))

    await waitFor(() => expect(screen.queryByRole('dialog')).not.toBeInTheDocument())
    expect(screen.getByRole('combobox', { name: /Team 1/ })).toHaveValue('Neues Team')
  })

  it('sendet ausgewählte Verweise und keine ausgeblendeten Felder', async () => {
    const onSaved = vi.fn()
    const fetch = mockFetch({
      ...OPTIONS,
      'POST /videos': (body) => ({ status: 201, body: { video: { ...(body as object), id: 9, status: 'pending' } } }),
    })
    renderApp(<VideoForm onSaved={onSaved} />)

    await userEvent.type(screen.getByLabelText('Titel *'), 'Lied')
    await chooseCategory('reports')
    await userEvent.type(screen.getByLabelText('Thema *'), 'Etwas')
    await chooseCategory('song')
    await userEvent.type(screen.getByLabelText('Link zum Video *'), 'https://youtu.be/x')
    await userEvent.click(screen.getByRole('combobox', { name: /Kanal/ }))
    await userEvent.click(await screen.findByRole('option', { name: 'Jugger TV' }))
    await userEvent.click(screen.getByRole('button', { name: 'Video einreichen' }))

    await waitFor(() => expect(onSaved).toHaveBeenCalled())
    const call = fetch.mock.calls.find(([url, init]) => url === '/api/videos' && init?.method === 'POST')!
    const body = JSON.parse(call[1]!.body as string)
    expect(body).toMatchObject({ name: 'Lied', category: 'song', channel_id: 1, topic: null })
  })

  it('zeigt Feldfehler aus der API an', async () => {
    mockFetch({
      ...OPTIONS,
      'POST /videos': {
        status: 400,
        body: { errors: [{ field: 'team_one_id', code: 'missing', message: 'x' }] },
      },
    })
    renderApp(<VideoForm onSaved={() => {}} />)
    await chooseCategory('match')
    await userEvent.click(screen.getByRole('button', { name: 'Video einreichen' }))
    expect(await screen.findByText('Pflichtfeld.')).toBeInTheDocument()
  })
})
