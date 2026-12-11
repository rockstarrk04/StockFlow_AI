import { Navigate, Outlet } from 'react-router-dom'
import { useAuth } from './useAuth.js'

export default function ProtectedRoute() {
  const { isLoading, user } = useAuth()

  if (isLoading) {
    return (
      <main className="page-message" role="status">
        <p>Checking your session...</p>
      </main>
    )
  }

  if (!user) {
    return <Navigate to="/login" replace />
  }

  return <Outlet />
}
