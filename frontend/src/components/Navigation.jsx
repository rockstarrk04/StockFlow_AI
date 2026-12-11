import { NavLink } from 'react-router-dom'

export default function Navigation({ ariaLabel = 'Main navigation', items }) {
  return (
    <nav aria-label={ariaLabel} className="navigation">
      {items.map(({ label, to }) => (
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
