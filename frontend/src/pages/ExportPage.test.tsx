import { screen } from '@testing-library/react'
import { makeUser, renderApp } from '../test/utils'
import ExportPage from './ExportPage'

describe('ExportPage', () => {
  it('beschreibt den Export und verlinkt den ZIP-Download', () => {
    renderApp(<ExportPage />, { route: '/admin/export', user: makeUser({ role: 'admin' }) })

    expect(screen.getByRole('heading', { name: 'Datenexport' })).toBeInTheDocument()
    expect(screen.getByText('videos.csv')).toBeInTheDocument()
    expect(screen.getByText('api_keys.csv')).toBeInTheDocument()
    expect(screen.getByText(/keine Passwörter, Tokens oder API-Keys/)).toBeInTheDocument()
    const link = screen.getByRole('link', { name: 'Export herunterladen (ZIP)' })
    expect(link).toHaveAttribute('href', '/api/admin/export')
    expect(link).toHaveAttribute('download')
  })
})
