import { Navigate } from 'react-router-dom'
import { atLeast, useAuth } from '../context/AuthContext'

/**
 * Guards a route. Redirects unauthenticated users to /login, and users whose
 * role is below `minRole` to the dashboard.
 */
export default function ProtectedRoute({ children, minRole }) {
  const { user, loading } = useAuth()

  if (loading) return <div className="container">Loading…</div>
  if (!user) return <Navigate to="/login" replace />
  if (minRole && !atLeast(user.role, minRole))
    return <Navigate to="/dashboard" replace />

  return children
}
