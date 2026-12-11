import { Link, Navigate, Route, Routes } from 'react-router-dom'
import { useAuth } from './useAuth.js'
import ProtectedRoute from './ProtectedRoute.jsx'
import DashboardLayout from '../layouts/DashboardLayout.jsx'
import AuthLayout from '../layouts/AuthLayout.jsx'
import DashboardPage from '../pages/DashboardPage.jsx'
import LoginPage from '../pages/LoginPage.jsx'
import RegisterPage from '../pages/RegisterPage.jsx'

function NotFoundPage() {
  return (
    <main className="page-message">
      <h1>Page not found</h1>
      <p>The page you requested does not exist.</p>
      <Link to="/login">Return to sign in</Link>
    </main>
  )
}

export default function App() {
  const { verificationError } = useAuth()

  return (
    <>
      {verificationError && (
        <p className="form-feedback form-feedback-error" role="alert">
          We could not verify your saved sign-in. Check your connection and
          refresh the page, or sign in again.
        </p>
      )}
      <Routes>
        <Route path="/" element={<Navigate to="/login" replace />} />
        <Route element={<AuthLayout />}>
          <Route path="/login" element={<LoginPage />} />
          <Route path="/register" element={<RegisterPage />} />
        </Route>
        <Route element={<ProtectedRoute />}>
          <Route element={<DashboardLayout />}>
            <Route path="/dashboard" element={<DashboardPage />} />
          </Route>
        </Route>
        <Route path="*" element={<NotFoundPage />} />
      </Routes>
    </>
  )
}
