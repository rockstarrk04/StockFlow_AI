import assert from 'node:assert/strict'
import test from 'node:test'
import { purchasesApi, salesApi } from './orders.js'

test('purchasesApi and salesApi require businessId and csrfToken on creation', () => {
  assert.throws(
    () => purchasesApi.list(null),
    /Select a business before loading or saving records\./,
  )
  assert.throws(
    () => salesApi.create(1, { items: [] }, ''),
    /CSRF token is unavailable/,
  )
  assert.equal('update' in purchasesApi, false)
  assert.equal('archive' in salesApi, false)
})
