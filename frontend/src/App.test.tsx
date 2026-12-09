import { render, screen } from '@testing-library/react'
import App from './App'

describe('App', () => {
  it('zeigt den App-Namen als Überschrift', () => {
    render(<App />)
    expect(screen.getByRole('heading', { name: 'Juggertube' })).toBeInTheDocument()
  })
})
