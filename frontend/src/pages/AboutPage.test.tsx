import { screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { vi } from 'vitest'
import App from '../App'
import { mockFetch, renderApp } from '../test/utils'

const EMPTY = { body: { items: [], page: 1, per_page: 20, total: 0, pages: 0 } }

describe('Über uns', () => {
  beforeEach(() => {
    vi.stubGlobal('scrollTo', vi.fn())
  })

  it('ist über den Hinweis auf der Startseite erreichbar', async () => {
    mockFetch({
      'GET /videos': EMPTY, 'GET /channels/options': EMPTY, 'GET /teams/options': EMPTY, 'GET /tournaments/options': EMPTY,
    })
    renderApp(<App />, { consent: false })
    expect(await screen.findByText(/Initiative des Deutschen Juggersportverbandes und des Jugger Media Kollektivs/))
      .toBeInTheDocument()

    await userEvent.click(screen.getByRole('link', { name: 'Mehr über uns' }))
    expect(screen.getByTestId('location')).toHaveTextContent('/ueber-uns')
    expect(screen.getByRole('heading', { level: 1, name: 'Über uns' })).toBeInTheDocument()
  })

  it('verlinkt Verband, YouTube-Kanal und Patreon', () => {
    renderApp(<App />, { route: '/ueber-uns', consent: false })
    const href = (name: string) => screen.getByRole('link', { name }).getAttribute('href')
    expect(href('Webseite des Deutschen Juggersportverbands')).toBe('https://juggersportverband.de/')
    expect(href('Youtube Kanal des Jugger Media Kollektivs')).toBe('https://www.youtube.com/@JuggerMedia')
    expect(href('Jugger Media Kollektiv auf Patreon unterstützen')).toBe('https://www.patreon.com/juggermediacollective')
  })
})
