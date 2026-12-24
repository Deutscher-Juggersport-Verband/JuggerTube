import { screen, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { vi } from 'vitest'
import App from '../App'
import { mockFetch, renderApp } from '../test/utils'

describe('Impressum und Datenschutz', () => {
  beforeEach(() => {
    vi.stubGlobal('scrollTo', vi.fn())
  })

  it('sind für Gäste über den Seitenfuß erreichbar', async () => {
    mockFetch({})
    renderApp(<App />, { route: '/impressum', consent: false })
    expect(screen.getByRole('heading', { level: 1, name: 'Impressum' })).toBeInTheDocument()
    expect(screen.getByRole('link', { name: 'unger.nalo@gmx.de' })).toHaveAttribute('href', 'mailto:unger.nalo@gmx.de')

    await userEvent.click(screen.getByRole('link', { name: 'Datenschutz' }))
    expect(screen.getByTestId('location')).toHaveTextContent('/datenschutz')
    expect(screen.getByRole('heading', { level: 1, name: 'Datenschutz' })).toBeInTheDocument()
    expect(window.scrollTo).toHaveBeenLastCalledWith({ top: 0, behavior: 'instant' })
  })

  it('sind auch im Cookie-Banner verlinkt, das den Seitenfuß verdeckt', () => {
    renderApp(<App />, { route: '/impressum' })
    const banner = within(screen.getByRole('dialog'))
    expect(banner.getByRole('link', { name: 'Impressum' })).toHaveAttribute('href', '/impressum')
    expect(banner.getByRole('link', { name: 'Datenschutz' })).toHaveAttribute('href', '/datenschutz')
  })

  it('hat im Inhaltsverzeichnis nur Links auf vorhandene Abschnitte und keinen Platzhaltertext', () => {
    const { container } = renderApp(<App />, { route: '/datenschutz', consent: false })
    const links = [...container.querySelectorAll('.index a')]
    expect(links.length).toBeGreaterThan(0)
    for (const link of links) {
      expect(document.getElementById(link.getAttribute('href')!.slice(1))).toBeInTheDocument()
    }
    expect(container).not.toHaveTextContent(/premium/i)
  })
})
