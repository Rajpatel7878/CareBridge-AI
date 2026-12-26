import { render, screen } from '@testing-library/react'
import { MemoryRouter } from 'react-router-dom'
import { describe, it, expect } from 'vitest'
import App from './App'
import { AuthProvider } from './context/AuthContext'

describe('App', () => {
  it('renders the CareBridge AI landing page', async () => {
    render(
      <MemoryRouter>
        <AuthProvider>
          <App />
        </AuthProvider>
      </MemoryRouter>,
    )
    expect(await screen.findByRole('heading', { name: /CareBridge AI/i })).toBeInTheDocument()
    expect(
      await screen.findByText(/helps patients, doctors, and healthcare administrators/i),
    ).toBeInTheDocument()
  })

  it('renders the 404 page for unknown routes', async () => {
    render(
      <MemoryRouter initialEntries={['/does-not-exist']}>
        <AuthProvider>
          <App />
        </AuthProvider>
      </MemoryRouter>,
    )
    expect(await screen.findByText(/page not found/i)).toBeInTheDocument()
  })

  it('redirects unauthenticated patient route to login', async () => {
    render(
      <MemoryRouter initialEntries={['/patient']}>
        <AuthProvider>
          <App />
        </AuthProvider>
      </MemoryRouter>,
    )
    expect(await screen.findByRole('heading', { name: /login/i })).toBeInTheDocument()
  })

  it('redirects unauthenticated doctor route to login', async () => {
    render(
      <MemoryRouter initialEntries={['/doctor']}>
        <AuthProvider>
          <App />
        </AuthProvider>
      </MemoryRouter>,
    )
    expect(await screen.findByRole('heading', { name: /login/i })).toBeInTheDocument()
  })

  it('redirects unauthenticated admin route to login', async () => {
    render(
      <MemoryRouter initialEntries={['/admin']}>
        <AuthProvider>
          <App />
        </AuthProvider>
      </MemoryRouter>,
    )
    expect(await screen.findByRole('heading', { name: /login/i })).toBeInTheDocument()
  })
})
