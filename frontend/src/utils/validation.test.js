import assert from 'node:assert/strict'
import test from 'node:test'
import {
  buildProductPayload,
  validateProductForm,
  validateSimpleName,
} from './validation.js'

test('validateSimpleName requires non-empty text within maxLength', () => {
  assert.equal(
    validateSimpleName('   ', { label: 'Category name', maxLength: 100 }),
    'Category name is required.',
  )
  assert.equal(
    validateSimpleName('A'.repeat(101), {
      label: 'Category name',
      maxLength: 100,
    }),
    'Category name must be 100 characters or fewer.',
  )
  assert.equal(
    validateSimpleName(' Beverages ', { label: 'Category name', maxLength: 100 }),
    '',
  )
})

test('validateProductForm rejects missing fields, negative values, and excess decimals', () => {
  const errors = validateProductForm({
    name: ' ',
    sku: '',
    cost_price: '-1.00',
    selling_price: '12.345',
    reorder_level: '-0.5',
  })

  assert.equal(errors.name, 'Product name is required.')
  assert.equal(errors.sku, 'SKU is required.')
  assert.equal(errors.cost_price, 'Cost price cannot be negative.')
  assert.equal(
    errors.selling_price,
    'Selling price can have at most 2 decimal places.',
  )
  assert.equal(errors.reorder_level, 'Reorder level cannot be negative.')
})

test('buildProductPayload trims strings, converts category, and omits quantity_on_hand', () => {
  const payload = buildProductPayload({
    name: ' Coffee Beans ',
    sku: ' COFFEE-01 ',
    category: '4',
    description: 'Medium roast',
    cost_price: '8.50',
    selling_price: '12.00',
    reorder_level: '5.000',
  })

  assert.deepEqual(payload, {
    name: 'Coffee Beans',
    sku: 'COFFEE-01',
    category: 4,
    description: 'Medium roast',
    cost_price: '8.50',
    selling_price: '12.00',
    reorder_level: '5.000',
  })
  assert.equal('quantity_on_hand' in payload, false)
})
