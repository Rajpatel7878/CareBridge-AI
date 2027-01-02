import { createContext, useContext, useEffect, useState } from 'react'
import { api } from '../services/apiClient'
import { useTranslation } from 'react-i18next'

export interface User {
  id: string
  email: string
  role: string
  status: string
  email_verified: boolean
  doctor_verification_status: string | null
}

export interface AuthContextType {
  user: User | null
  loading: boolean
  error: string | null
  login: (email: string, password: string) => Promise<void>
  register: (email: string, password: string, full_name?: string, role?: string) => Promise<void>
  logout: () => Promise<void>
  restoreSession: () => Promise<void>
}

const AuthContext = createContext<AuthContextType | undefined>(undefined)

// eslint-disable-next-line react-refresh/only-export-components
export function useAuth(): AuthContextType {
  const context = useContext(AuthContext)
  if (!context) {
    throw new Error('useAuth must be used within an AuthProvider')
  }
  return context
}

export function AuthProvider({ children }: { children: React.ReactNode }) {
  const { t } = useTranslation()
  const [user, setUser] = useState<User | null>(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    restoreSession()
  }, [])

  async function login(email: string, password: string) {
    setError(null)
    setLoading(true)
    try {
      const r = await api.post<UserResponse>('/api/v1/auth/login', { email, password })
      setUser(r.user)
      setError(null)
    } catch {
      setError(t('auth.loginFailed'))
      setUser(null)
    } finally {
      setLoading(false)
    }
  }

  async function register(email: string, password: string, full_name?: string, role?: string) {
    setError(null)
    setLoading(true)
    try {
      const r = await api.post<UserResponse>('/api/v1/auth/register', {
        email,
        password,
        full_name,
        role,
      })
      setUser(r.user)
      setError(null)
    } catch {
      setError(t('auth.registrationFailed'))
      setUser(null)
    } finally {
      setLoading(false)
    }
  }

  async function logout() {
    setError(null)
    try {
      await api.post<void>('/api/v1/auth/logout')
    } catch {
      // ignore logout errors on purpose; clear state anyway
    }
    setUser(null)
    setError(null)
  }

  async function restoreSession() {
    setLoading(true)
    setError(null)
    try {
      const r = await api.get<UserResponse | User>('/api/v1/auth/me')
      setUser('user' in r ? r.user : r)
    } catch {
      setUser(null)
    } finally {
      setLoading(false)
    }
  }

  return (
    <AuthContext.Provider value={{ user, loading, error, login, register, logout, restoreSession }}>
      {children}
    </AuthContext.Provider>
  )
}

export interface UserResponse {
  user: User
}
