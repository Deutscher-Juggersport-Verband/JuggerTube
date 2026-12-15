import { screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { Route, Routes } from 'react-router'
import { makeUser, mockFetch, renderApp } from '../test/utils'
import VideoDetailPage from './VideoDetailPage'

const base = {
  id: 5, name: 'Finale', category: 'match', video_link: 'https://www.youtube.com/watch?v=abcdefg',
  upload_date: '2025-06-20', date_of_recording: '2025-06-15', comment: 'Tolles Spiel', game_system: 'stones',
  weapon_type: null, topic: null, guests: null,
  channel: { id: 1, name: 'Jugger TV', channel_link: 'https://youtube.com/@tv' },
  tournament: { id: 1, name: 'DM', jtr_link: null }, team_one: { id: 1, name: 'Pink Pain' },
  team_two: { id: 2, name: 'Rigor Mortis' },
}

function renderDetail(user = makeUser({ role: 'user' }), { consent }: { consent?: boolean } = { consent: true }) {
  return renderApp(
    <Routes><Route path="/videos/:id" element={<VideoDetailPage />} /></Routes>,
    { route: '/videos/5', user, consent },
  )
}

describe('VideoDetailPage', () => {
  it('bettet YouTube ein und zeigt alle Felder, aber keine internen', async () => {
    mockFetch({ 'GET /videos/5': { body: { video: base } } })
    renderDetail()

    expect(await screen.findByRole('heading', { name: 'Finale' })).toBeInTheDocument()
    expect(screen.getByTitle('Finale')).toHaveAttribute('src', 'https://www.youtube-nocookie.com/embed/abcdefg')
    for (const text of ['Spiel', 'Jugger TV', 'DM', 'Pink Pain', 'Rigor Mortis', 'Steine', 'Tolles Spiel']) {
      expect(screen.getByText(text)).toBeInTheDocument()
    }
    expect(screen.queryByText('Intern')).not.toBeInTheDocument()
    expect(screen.queryByRole('link', { name: 'Bearbeiten' })).not.toBeInTheDocument()
  })

  it('lädt den Player ohne Einwilligung erst nach Klick (einmalig)', async () => {
    mockFetch({ 'GET /videos/5': { body: { video: base } } })
    renderDetail(undefined, {})

    await screen.findByRole('heading', { name: 'Finale' })
    expect(document.querySelector('iframe')).toBeNull()
    await userEvent.click(screen.getByRole('button', { name: 'Video laden' }))
    expect(screen.getByTitle('Finale')).toHaveAttribute('src', 'https://www.youtube-nocookie.com/embed/abcdefg')
    expect(localStorage.getItem('jt-consent')).toBeNull()
  })

  it('„YouTube immer laden“ speichert die Einwilligung', async () => {
    mockFetch({ 'GET /videos/5': { body: { video: base } } })
    renderDetail(undefined, { consent: false })

    await userEvent.click(await screen.findByRole('button', { name: 'YouTube immer laden' }))
    expect(screen.getByTitle('Finale')).toBeInTheDocument()
    expect(JSON.parse(localStorage.getItem('jt-consent')!)).toMatchObject({ youtube: true })
  })

  it('zeigt bei anderen Plattformen nur den Link', async () => {
    mockFetch({ 'GET /videos/5': { body: { video: { ...base, video_link: 'https://vimeo.com/1' } } } })
    renderDetail()
    expect(await screen.findByRole('link', { name: 'Video ansehen' })).toHaveAttribute('href', 'https://vimeo.com/1')
    expect(document.querySelector('iframe')).toBeNull()
  })

  it('zeigt MODERATOR/ADMIN interne Felder und den Bearbeiten-Link', async () => {
    mockFetch({ 'GET /videos/5': { body: { video: {
      ...base, status: 'pending', uploader: null, reviewed_by: null, reviewed_at: null,
      created_at: '2025-06-21T10:00:00Z',
    } } } })
    renderDetail(makeUser({ role: 'moderator' }))
    expect(await screen.findByText('Intern')).toBeInTheDocument()
    expect(screen.getByText('Ausstehend')).toBeInTheDocument()
    expect(screen.getByText('anonym')).toBeInTheDocument()
    expect(screen.getByRole('link', { name: 'Bearbeiten' })).toHaveAttribute('href', '/videos/5/edit')
  })

  it('zeigt „nicht gefunden“ bei 404', async () => {
    mockFetch({ 'GET /videos/5': { status: 404, body: { errors: [{ code: 'not_found', message: 'x' }] } } })
    renderDetail()
    expect(await screen.findByRole('heading', { name: 'Seite nicht gefunden' })).toBeInTheDocument()
  })
})
