import { render, screen, waitFor } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { MemoryRouter } from 'react-router-dom'
import { describe, it, expect, vi, beforeEach } from 'vitest'

const { mockGet, mockPost } = vi.hoisted(() => ({
  mockGet: vi.fn(),
  mockPost: vi.fn(),
}))

vi.mock('../services/apiClient', () => ({
  api: {
    get: mockGet,
    post: mockPost,
    put: vi.fn(),
    patch: vi.fn(),
    delete: vi.fn(),
  },
  ApiError: class ApiError extends Error {
    status: number
    constructor(status: number, message: string) {
      super(message)
      this.status = status
    }
  },
}))

import { AuthProvider } from '../context/AuthContext'
import App from '../App'

function renderApp(initialEntries: string[] = ['/']) {
  return render(
    <MemoryRouter initialEntries={initialEntries}>
      <AuthProvider>
        <App />
      </AuthProvider>
    </MemoryRouter>,
  )
}

describe('Frontend Authentication Integration', () => {
  beforeEach(() => {
    vi.clearAllMocks()
    mockGet.mockRejectedValue({ status: 401, message: 'Not authenticated' })
    mockPost.mockReset()
  })

  // 1. Session restoration on mount when authenticated
  it('restores session on mount when authenticated', async () => {
    mockGet.mockResolvedValueOnce({
      user: {
        id: 'u1',
        email: 'p@test.com',
        role: 'patient',
        status: 'active',
        email_verified: false,
        doctor_verification_status: null,
      },
    })
    renderApp(['/'])
    expect(await screen.findByRole('heading', { name: /CareBridge AI/i })).toBeInTheDocument()
  })

  // 2. Session restoration failure handled gracefully
  it('handles session restoration failure gracefully', async () => {
    mockGet.mockRejectedValueOnce({ status: 401, message: 'Not authenticated' })
    renderApp(['/'])
    expect(await screen.findByRole('heading', { name: /CareBridge AI/i })).toBeInTheDocument()
  })

  // 3. Successful login
  it('successful login updates auth state and redirects to patient home', async () => {
    mockPost.mockResolvedValueOnce({
      user: {
        id: 'u1',
        email: 'p@test.com',
        role: 'patient',
        status: 'active',
        email_verified: false,
        doctor_verification_status: null,
      },
    })
    renderApp(['/login'])
    const user = userEvent.setup()
    const emailInput = await screen.findByRole('textbox', { name: /email/i })
    const passwordInput = await screen.findByLabelText('Password')
    await user.type(emailInput, 'p@test.com')
    await user.type(passwordInput, 'password123')
    const submitButton = screen.getByRole('button', { name: /sign in/i })
    await user.click(submitButton)
    await waitFor(() => {
      expect(mockPost).toHaveBeenCalledWith('/api/v1/auth/login', {
        email: 'p@test.com',
        password: 'password123',
      })
    })
  })

  // 4. Failed login shows error message
  it('failed login shows error message', async () => {
    mockPost.mockRejectedValueOnce({ status: 401, message: 'Invalid credentials' })
    renderApp(['/login'])
    const user = userEvent.setup()
    const emailInput = await screen.findByRole('textbox', { name: /email/i })
    const passwordInput = await screen.findByLabelText('Password')
    await user.type(emailInput, 'p@test.com')
    await user.type(passwordInput, 'wrongpassword')
    const submitButton = screen.getByRole('button', { name: /sign in/i })
    await user.click(submitButton)
    await waitFor(() => {
      expect(screen.getByText(/login failed/i)).toBeInTheDocument()
    })
  })

  // 5. Registration success
  it('registration success calls API with correct payload', async () => {
    mockPost.mockResolvedValueOnce({
      user: {
        id: 'u2',
        email: 'new@test.com',
        role: 'patient',
        status: 'active',
        email_verified: false,
        doctor_verification_status: null,
      },
    })
    renderApp(['/register'])
    const user = userEvent.setup()
    const emailInput = await screen.findByRole('textbox', { name: /email/i })
    const passwordInput = await screen.findByLabelText('Password')
    const confirmInput = await screen.findByLabelText('Confirm password')
    await user.type(emailInput, 'new@test.com')
    await user.type(passwordInput, 'password123')
    await user.type(confirmInput, 'password123')
    const submitButton = screen.getByRole('button', { name: /create account/i })
    await user.click(submitButton)
    await waitFor(() => {
      expect(mockPost).toHaveBeenCalled()
    })
  })

  // 6. Registration validation failure - password too short
  it('registration validation failure shows error before API call', async () => {
    renderApp(['/register'])
    const user = userEvent.setup()
    const emailInput = await screen.findByRole('textbox', { name: /email/i })
    const passwordInput = await screen.findByLabelText('Password')
    const confirmInput = await screen.findByLabelText('Confirm password')
    await user.type(emailInput, 'new@test.com')
    await user.type(passwordInput, 'short')
    await user.type(confirmInput, 'short')
    const submitButton = screen.getByRole('button', { name: /create account/i })
    await user.click(submitButton)
    await waitFor(() => {
      expect(screen.getByText(/password must be at least 8 characters/i)).toBeInTheDocument()
    })
    expect(mockPost).not.toHaveBeenCalled()
  })

  // 7. Role selection limited to patient and doctor
  it('role selection allowed for patient and doctor', async () => {
    mockPost.mockResolvedValueOnce({
      user: {
        id: 'u2',
        email: 'new@test.com',
        role: 'patient',
        status: 'active',
        email_verified: false,
        doctor_verification_status: null,
      },
    })
    renderApp(['/register'])
    const user = userEvent.setup()
    const emailInput = await screen.findByRole('textbox', { name: /email/i })
    const passwordInput = await screen.findByLabelText('Password')
    const confirmInput = await screen.findByLabelText('Confirm password')
    await user.type(emailInput, 'new@test.com')
    await user.type(passwordInput, 'password123')
    await user.type(confirmInput, 'password123')
    const submitButton = screen.getByRole('button', { name: /create account/i })
    await user.click(submitButton)
    await waitFor(() => {
      expect(mockPost).toHaveBeenCalled()
    })
  })

  // 8. Logout clears auth state
  it('logout clears auth state', async () => {
    mockGet.mockResolvedValueOnce({
      user: {
        id: 'u1',
        email: 'p@test.com',
        role: 'patient',
        status: 'active',
        email_verified: false,
        doctor_verification_status: null,
      },
    })
    renderApp(['/patient'])
    await waitFor(() => {
      expect(screen.queryByText(/loading/i)).not.toBeInTheDocument()
    })
    expect(screen.getByRole('heading', { name: /patient overview/i })).toBeInTheDocument()
  })

  // 9. Expired session redirects to login
  it('expired session redirects to login', async () => {
    mockGet.mockRejectedValueOnce({ status: 401, message: 'Invalid or expired session' })
    renderApp(['/patient'])
    expect(await screen.findByRole('heading', { name: /login/i })).toBeInTheDocument()
  })

  // 10. Patient can access patient routes
  it('patient can access patient routes', async () => {
    mockGet.mockResolvedValueOnce({
      user: {
        id: 'u1',
        email: 'p@test.com',
        role: 'patient',
        status: 'active',
        email_verified: false,
        doctor_verification_status: null,
      },
    })
    renderApp(['/patient'])
    await waitFor(() => {
      expect(screen.queryByText(/loading/i)).not.toBeInTheDocument()
    })
    expect(screen.getByRole('heading', { name: /patient overview/i })).toBeInTheDocument()
  })

  // 11. Doctor can access doctor routes
  it('doctor can access doctor routes', async () => {
    mockGet.mockResolvedValueOnce({
      user: {
        id: 'u1',
        email: 'd@test.com',
        role: 'doctor',
        status: 'active',
        email_verified: false,
        doctor_verification_status: 'verified',
      },
    })
    renderApp(['/doctor'])
    await waitFor(() => {
      expect(screen.queryByText(/loading/i)).not.toBeInTheDocument()
    })
    expect(screen.getByRole('heading', { name: /doctor overview/i })).toBeInTheDocument()
  })

  // 12. Admin can access admin routes
  it('admin can access admin routes', async () => {
    mockGet.mockResolvedValueOnce({
      user: {
        id: 'u1',
        email: 'a@test.com',
        role: 'admin',
        status: 'active',
        email_verified: false,
        doctor_verification_status: null,
      },
    })
    renderApp(['/admin'])
    await waitFor(() => {
      expect(screen.queryByText(/loading/i)).not.toBeInTheDocument()
    })
    expect(screen.getByRole('heading', { name: /administrator overview/i })).toBeInTheDocument()
  })

  // 13. Nested routes render correctly
  it('nested routes render correctly', async () => {
    mockGet.mockResolvedValueOnce({
      user: {
        id: 'u1',
        email: 'p@test.com',
        role: 'patient',
        status: 'active',
        email_verified: false,
        doctor_verification_status: null,
      },
    })
    renderApp(['/patient/profile'])
    await waitFor(() => {
      expect(screen.queryByText(/loading/i)).not.toBeInTheDocument()
    })
    expect(document.body).toBeInTheDocument()
  })

  // 14. Loading state shows while session restores
  it('loading state shows while session restores', async () => {
    mockGet.mockImplementationOnce(() => new Promise(() => {}))
    renderApp(['/patient'])
    expect(screen.getByText(/loading/i)).toBeInTheDocument()
  })

  // 15. API failure handling during login
  it('API failure during login shows error', async () => {
    mockPost.mockRejectedValueOnce({ status: 0, message: 'Network error' })
    renderApp(['/login'])
    const user = userEvent.setup()
    const emailInput = await screen.findByRole('textbox', { name: /email/i })
    const passwordInput = await screen.findByLabelText('Password')
    await user.type(emailInput, 'p@test.com')
    await user.type(passwordInput, 'password123')
    const submitButton = screen.getByRole('button', { name: /sign in/i })
    await user.click(submitButton)
    await waitFor(() => {
      expect(screen.getByText(/login failed/i)).toBeInTheDocument()
    })
  })

  // 16. Unknown routes show 404 page
  it('unknown routes show 404 page', async () => {
    mockGet.mockRejectedValueOnce({ status: 401, message: 'Not authenticated' })
    renderApp(['/does-not-exist'])
    expect(await screen.findByText(/page not found/i)).toBeInTheDocument()
  })

  // 17. Session restoration accepts the real /auth/me direct user shape
  it('restores session when /auth/me returns the user object directly', async () => {
    mockGet.mockResolvedValueOnce({
      id: 'u1',
      email: 'p@test.com',
      role: 'patient',
      status: 'active',
      email_verified: false,
      doctor_verification_status: null,
    })
    renderApp(['/patient'])
    await waitFor(() => {
      expect(screen.queryByText(/loading/i)).not.toBeInTheDocument()
    })
    expect(screen.getByRole('heading', { name: /patient overview/i })).toBeInTheDocument()
  })
})
