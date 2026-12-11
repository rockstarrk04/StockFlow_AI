import assert from 'node:assert/strict'
import test from 'node:test'
import { getVisibleNavigationItems } from './navigation.js'

const items = [
  { to: '/dashboard', label: 'Overview', roles: ['admin', 'staff'] },
  { to: '/members', label: 'Members', roles: ['admin'] },
  { to: '/stock', label: 'Stock tasks', roles: ['staff'] },
]

test('Admin navigation includes shared and Admin-only items', () => {
  const visibleItems = getVisibleNavigationItems(items, 'admin')

  assert.deepEqual(
    visibleItems.map(({ label }) => label),
    ['Overview', 'Members'],
  )
})

test('Staff navigation includes shared and Staff-only items', () => {
  const visibleItems = getVisibleNavigationItems(items, 'staff')

  assert.deepEqual(
    visibleItems.map(({ label }) => label),
    ['Overview', 'Stock tasks'],
  )
})

test('items without a role restriction remain visible', () => {
  const unrestrictedItem = { to: '/help', label: 'Help' }

  assert.deepEqual(
    getVisibleNavigationItems([unrestrictedItem], null),
    [unrestrictedItem],
  )
})
