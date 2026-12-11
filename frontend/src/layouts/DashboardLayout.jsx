import { Link, Outlet } from 'react-router-dom'
import Navigation from '../components/Navigation.jsx'

const dashboardLinks = [
  { to: '/dashboard', label: 'Overview' },
]

export default function DashboardLayout() {
  return (
    <div className="dashboard-layout">
      <header className="dashboard-header">
        <Link className="brand" to="/dashboard">
          StockFlow AI
        </Link>
        <Link className="dashboard-header-link" to="/login">
          Sign in
        </Link>
      </header>
      <div className="dashboard-body">
        <aside className="dashboard-sidebar">
          <p className="dashboard-sidebar-label">Workspace</p>
          <Navigation
            ariaLabel="Dashboard navigation"
            items={dashboardLinks}
          />
        </aside>
        <main className="dashboard-main">
          <Outlet />
        </main>
      </div>
    </div>
  )
}
