import assert from 'node:assert/strict'
import test from 'node:test'
import {
  buildOrderPayload,
  buildProductPayload,
  computeOrderPreviewTotal,
  validateOrderForm,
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

test('validateOrderForm requires valid quantities, explicit prices, and checks duplicate-row sale stock', () => {
  const productsById = new Map([
    [1, { id: 1, name: 'Milk', sku: 'MILK-1', quantity_on_hand: '3.000' }],
  ])

  const invalidPurchase = validateOrderForm({
    isSale: false,
    items: [{ product: '1', quantity: '0', unit_cost: '' }],
    priceField: 'unit_cost',
    priceLabel: 'Unit cost',
    productsById,
  })
  assert.equal(
    invalidPurchase.itemErrors[0].quantity,
    'Quantity must be greater than 0.',
  )
  assert.equal(
    invalidPurchase.itemErrors[0].unit_cost,
    'Unit cost is required.',
  )

  const oversoldSale = validateOrderForm({
    isSale: true,
    items: [
      { product: '1', quantity: '2.000', unit_price: '5.00' },
      { product: '1', quantity: '1.500', unit_price: '5.50' },
    ],
    priceField: 'unit_price',
    priceLabel: 'Unit price',
    productsById,
  })
  assert.match(
    oversoldSale.itemErrors[0].quantity,
    /Insufficient stock \(3\.000 available, 3\.500 requested\)/,
  )
  assert.match(
    oversoldSale.itemErrors[1].quantity,
    /Insufficient stock \(3\.000 available, 3\.500 requested\)/,
  )
})

test('buildOrderPayload and computeOrderPreviewTotal preserve exact decimal totals', () => {
  const items = [
    { product: '1', quantity: '2.500', unit_price: '4.20' },
    { product: '2', quantity: '1.000', unit_price: '3.50' },
  ]

  assert.deepEqual(
    buildOrderPayload({
      contactField: 'customer',
      contactId: '',
      items,
      priceField: 'unit_price',
    }),
    {
      customer: null,
      items: [
        { product: 1, quantity: '2.500', unit_price: '4.20' },
        { product: 2, quantity: '1.000', unit_price: '3.50' },
      ],
    },
  )
  assert.equal(computeOrderPreviewTotal(items, 'unit_price'), '14.00')
})
