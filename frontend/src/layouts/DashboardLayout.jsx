import { useState } from 'react'
import { Link, Outlet, useNavigate } from 'react-router-dom'
import { useAuth } from '../app/useAuth.js'
import Navigation from '../components/Navigation.jsx'

const dashboardLinks = [
  { to: '/dashboard', label: 'Overview', roles: ['admin', 'staff'] },
  { to: '/products', label: 'Products', roles: ['admin', 'staff'] },
  { to: '/categories', label: 'Categories', roles: ['admin', 'staff'] },
  { to: '/suppliers', label: 'Suppliers', roles: ['admin', 'staff'] },
  { to: '/customers', label: 'Customers', roles: ['admin', 'staff'] },
  { to: '/purchases', label: 'Purchases', roles: ['admin', 'staff'] },
  { to: '/sales', label: 'Sales', roles: ['admin', 'staff'] },
  { to: '/reports', label: 'Reports', roles: ['admin'] },
  { to: '/forecast', label: 'Forecast', roles: ['admin'] },
  { to: '/assistant', label: 'AI Assistant', roles: ['admin', 'staff'] },
]

export default function DashboardLayout() {
  const navigate = useNavigate()
  const {
    activeBusinessId,
    activeMembership,
    memberships,
    selectBusiness,
    signOut,
  } = useAuth()
  const [isSigningOut, setIsSigningOut] = useState(false)
  const [logoutError, setLogoutError] = useState('')

  async function handleSignOut() {
    setIsSigningOut(true)
    setLogoutError('')

    try {
      await signOut()
      navigate('/login', { replace: true })
    } catch {
      setLogoutError('Unable to sign out. Please try again.')
    } finally {
      setIsSigningOut(false)
    }
  }

  return (
    <div className="dashboard-layout">
      <header className="dashboard-header">
        <Link className="brand" to="/dashboard">
          StockFlow AI
        </Link>
        <div className="dashboard-header-actions">
          {memberships.length > 1 && (
            <label className="dashboard-business-picker">
              <span>Business</span>
              <select
                aria-label="Active business"
                onChange={(event) => selectBusiness(event.target.value)}
                value={activeBusinessId ?? ''}
              >
                {memberships.map((membership) => (
                  <option
                    key={membership.business_id}
                    value={membership.business_id}
                  >
                    {membership.business_name} (
                    {membership.role === 'admin' ? 'Admin' : 'Staff'})
                  </option>
                ))}
              </select>
            </label>
          )}
          <button
            className="dashboard-header-link"
            disabled={isSigningOut}
            onClick={handleSignOut}
            type="button"
          >
            {isSigningOut ? 'Signing out...' : 'Sign out'}
          </button>
        </div>
      </header>
      {logoutError && (
        <p className="form-feedback form-feedback-error" role="alert">
          {logoutError}
        </p>
      )}
      <div className="dashboard-body">
        <aside className="dashboard-sidebar">
          <p className="dashboard-sidebar-label">Workspace</p>
          <Navigation
            ariaLabel="Dashboard navigation"
            items={dashboardLinks}
            role={activeMembership?.role}
          />
        </aside>
        <main className="dashboard-main">
          <Outlet key={activeBusinessId ?? 'no-business'} />
        </main>
      </div>
    </div>
  )
}
