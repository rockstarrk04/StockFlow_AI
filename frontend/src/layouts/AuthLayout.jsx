import { Link, Outlet } from 'react-router-dom'
import Navigation from '../components/Navigation.jsx'

const authLinks = [
  { to: '/login', label: 'Sign in' },
  { to: '/register', label: 'Register' },
]

export default function AuthLayout() {
  return (
    <div className="auth-layout">
      <header className="auth-header">
        <Link className="brand" to="/login">
          StockFlow AI
        </Link>
        <Navigation items={authLinks} />
      </header>
      <main className="auth-main">
        <Outlet />
      </main>
    </div>
  )
}
