import assert from 'node:assert/strict'
import test from 'node:test'
import {
  buildQueryString,
  createBusinessResourceClient,
} from './businessResources.js'

test('buildQueryString omits empty parameters and encodes active filters', () => {
  assert.equal(buildQueryString({ search: '', category: undefined, page: null }), '')
  assert.equal(
    buildQueryString({
      search: 'coffee',
      category: 2,
      is_archived: 'false',
      page: 1,
      page_size: 20,
    }),
    '?search=coffee&category=2&is_archived=false&page=1&page_size=20',
  )
})

test('createBusinessResourceClient requires businessId and csrfToken on writes', async () => {
  const client = createBusinessResourceClient('products')

  assert.throws(
    () => client.list(null),
    /Select a business before loading or saving records\./,
  )
  assert.throws(
    () => client.create(1, { name: 'Milk', sku: 'MILK-1' }, ''),
    /CSRF token is unavailable/,
  )
  assert.throws(
    () => client.update(1, 2, { name: 'Milk' }, null),
    /CSRF token is unavailable/,
  )
  assert.throws(
    () => client.archive(1, 2, undefined),
    /CSRF token is unavailable/,
  )
})
