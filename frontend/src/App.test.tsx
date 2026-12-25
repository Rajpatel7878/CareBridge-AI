import { render, screen } from '@testing-library/react'
import { MemoryRouter } from 'react-router-dom'
import App from './App'

describe('App', () => {
  it('renders the CareBridge AI landing page', () => {
    render(
      <MemoryRouter>
        <App />
      </MemoryRouter>,
    )
    expect(screen.getByRole('heading', { name: /CareBridge AI/i })).toBeInTheDocument()
    expect(screen.getByText(/secure healthcare coordination platform/i)).toBeInTheDocument()
  })
})
