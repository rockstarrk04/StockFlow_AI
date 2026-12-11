export function getVisibleNavigationItems(items, role) {
  return items.filter(({ roles }) => !roles || roles.includes(role))
}
