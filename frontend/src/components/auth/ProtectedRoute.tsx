import { Navigate, Outlet, useLocation } from 'react-router-dom'
import { useAuth } from '../../context/AuthContext'

interface ProtectedRouteProps {
  allowedRoles: string[]
}

export function ProtectedRoute({ allowedRoles }: ProtectedRouteProps) {
  const { user, loading } = useAuth()
  const location = useLocation()

  if (loading) {
    return <div className="p-8 text-center text-sm text-[var(--cb-text-muted)]">Loading...</div>
  }

  if (!user) {
    return <Navigate to="/login" state={{ from: location }} replace />
  }

  if (!allowedRoles.includes(user.role)) {
    const homeMap: Record<string, string> = {
      patient: '/patient',
      doctor: '/doctor',
      admin: '/admin',
    }
    const target = homeMap[user.role] ?? '/'
    return <Navigate to={target} replace />
  }

  return <Outlet />
}
