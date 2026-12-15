import { screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import Layout from '../components/Layout'
import { renderApp } from '../test/utils'
import { CONSENT_KEY } from './ConsentContext'

const banner = () => screen.queryByRole('dialog', { name: 'Cookies und externe Inhalte' })
const stored = () => JSON.parse(localStorage.getItem(CONSENT_KEY) ?? 'null')

describe('ConsentBanner', () => {
  it('erscheint ohne Entscheidung und speichert „Nur notwendige“', async () => {
    renderApp(<Layout />)
    expect(banner()).toBeInTheDocument()

    await userEvent.click(screen.getByRole('button', { name: 'Nur notwendige' }))
    expect(banner()).not.toBeInTheDocument()
    expect(stored()).toMatchObject({ version: 1, youtube: false })
  })

  it('speichert die Zustimmung zu YouTube', async () => {
    renderApp(<Layout />)
    await userEvent.click(screen.getByRole('button', { name: 'YouTube-Inhalte erlauben' }))
    expect(banner()).not.toBeInTheDocument()
    expect(stored()).toMatchObject({ youtube: true })
  })

  it('bleibt nach einer Entscheidung zu und lässt sich über den Fuß wieder öffnen', async () => {
    renderApp(<Layout />, { consent: true })
    expect(banner()).not.toBeInTheDocument()

    await userEvent.click(screen.getByRole('button', { name: 'Cookie-Einstellungen' }))
    expect(banner()).toBeInTheDocument()
    expect(screen.getByText('Aktuell: YouTube-Inhalte erlaubt')).toBeInTheDocument()
    await userEvent.click(screen.getByRole('button', { name: 'Nur notwendige' }))
    expect(stored()).toMatchObject({ youtube: false })
  })

  it('fragt bei veralteter Version erneut', () => {
    localStorage.setItem(CONSENT_KEY, JSON.stringify({ version: 0, youtube: true, decidedAt: 'x' }))
    renderApp(<Layout />)
    expect(banner()).toBeInTheDocument()
  })
})
