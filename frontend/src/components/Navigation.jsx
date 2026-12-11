import { NavLink } from 'react-router-dom'
import { getVisibleNavigationItems } from './navigation.js'

export default function Navigation({
  ariaLabel = 'Main navigation',
  items,
  role,
}) {
  const visibleItems = getVisibleNavigationItems(items, role)

  return (
    <nav aria-label={ariaLabel} className="navigation">
      {visibleItems.map(({ label, to }) => (
        <NavLink
          className={({ isActive }) =>
            isActive ? 'navigation-link active' : 'navigation-link'
          }
          key={to}
          to={to}
        >
          {label}
        </NavLink>
      ))}
    </nav>
  )
}
