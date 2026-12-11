function validateDecimalField(
  rawValue,
  { label, maxDigits, decimalPlaces, required = false },
) {
  const trimmed = String(rawValue ?? '').trim()
  if (!trimmed) {
    return required ? `${label} is required.` : ''
  }

  const decimalPattern = new RegExp(`^-?\\d+(?:\\.\\d{1,${decimalPlaces}})?$`)
  if (!/^-?\d+(?:\.\d+)?$/.test(trimmed)) {
    return `${label} must be a valid number.`
  }

  const numericValue = Number(trimmed)
  if (!Number.isFinite(numericValue) || numericValue < 0) {
    return `${label} cannot be negative.`
  }

  if (!decimalPattern.test(trimmed)) {
    return `${label} can have at most ${decimalPlaces} decimal places.`
  }

  const digitCount = trimmed.replace('-', '').replace('.', '').length
  if (digitCount > maxDigits) {
    return `${label} exceeds the maximum allowed digits.`
  }

  return ''
}

export function validateSimpleName(rawName, { label = 'Name', maxLength = 255 } = {}) {
  const trimmed = String(rawName ?? '').trim()
  if (!trimmed) {
    return `${label} is required.`
  }
  if (trimmed.length > maxLength) {
    return `${label} must be ${maxLength} characters or fewer.`
  }
  return ''
}

export function validateProductForm(values) {
  const errors = {}

  const nameError = validateSimpleName(values.name, {
    label: 'Product name',
    maxLength: 255,
  })
  if (nameError) {
    errors.name = nameError
  }

  const skuError = validateSimpleName(values.sku, {
    label: 'SKU',
    maxLength: 100,
  })
  if (skuError) {
    errors.sku = skuError
  }

  const costError = validateDecimalField(values.cost_price, {
    label: 'Cost price',
    maxDigits: 12,
    decimalPlaces: 2,
  })
  if (costError) {
    errors.cost_price = costError
  }

  const sellingError = validateDecimalField(values.selling_price, {
    label: 'Selling price',
    maxDigits: 12,
    decimalPlaces: 2,
  })
  if (sellingError) {
    errors.selling_price = sellingError
  }

  const reorderError = validateDecimalField(values.reorder_level, {
    label: 'Reorder level',
    maxDigits: 14,
    decimalPlaces: 3,
  })
  if (reorderError) {
    errors.reorder_level = reorderError
  }

  return errors
}

export function buildProductPayload(values) {
  const payload = {
    name: values.name.trim(),
    sku: values.sku.trim(),
    category: values.category ? Number(values.category) : null,
    description: values.description ?? '',
  }

  const costPrice = String(values.cost_price ?? '').trim()
  const sellingPrice = String(values.selling_price ?? '').trim()
  const reorderLevel = String(values.reorder_level ?? '').trim()

  if (costPrice !== '') {
    payload.cost_price = costPrice
  }
  if (sellingPrice !== '') {
    payload.selling_price = sellingPrice
  }
  if (reorderLevel !== '') {
    payload.reorder_level = reorderLevel
  }

  return payload
}

export function toScaledInt(rawValue, decimalPlaces) {
  const trimmed = String(rawValue ?? '').trim()
  if (!/^\d+(?:\.\d+)?$/.test(trimmed)) {
    return null
  }
  const [whole, fraction = ''] = trimmed.split('.')
  if (fraction.length > decimalPlaces) {
    return null
  }
  const paddedFraction = fraction.padEnd(decimalPlaces, '0')
  return Number(whole) * 10 ** decimalPlaces + Number(paddedFraction)
}

export function formatThousandths(thousandths) {
  return (thousandths / 1000).toFixed(3)
}

export function validateOrderForm({
  isSale,
  items,
  priceField,
  priceLabel,
  productsById,
}) {
  const itemErrors = []
  let formError = ''

  if (!Array.isArray(items) || items.length === 0) {
    return {
      formError: 'Add at least one line item before submitting.',
      itemErrors,
    }
  }

  const requestedThousandthsByProduct = new Map()

  for (let index = 0; index < items.length; index += 1) {
    const item = items[index]
    const rowErrors = {}
    const productId = Number(item.product)
    const product = item.product ? productsById.get(productId) : null

    if (!item.product || !product) {
      rowErrors.product = 'Select an active product.'
    }

    const quantityError = validateDecimalField(item.quantity, {
      label: 'Quantity',
      maxDigits: 14,
      decimalPlaces: 3,
      required: true,
    })
    if (quantityError) {
      rowErrors.quantity = quantityError
    } else {
      const quantityThousandths = toScaledInt(item.quantity, 3)
      if (quantityThousandths === null || quantityThousandths <= 0) {
        rowErrors.quantity = 'Quantity must be greater than 0.'
      } else if (product) {
        requestedThousandthsByProduct.set(
          productId,
          (requestedThousandthsByProduct.get(productId) ?? 0) +
            quantityThousandths,
        )
      }
    }

    const priceError = validateDecimalField(item[priceField], {
      label: priceLabel,
      maxDigits: 12,
      decimalPlaces: 2,
      required: true,
    })
    if (priceError) {
      rowErrors[priceField] = priceError
    }

    itemErrors.push(rowErrors)
  }

  if (isSale) {
    for (let index = 0; index < items.length; index += 1) {
      const item = items[index]
      if (itemErrors[index].quantity || !item.product) {
        continue
      }

      const productId = Number(item.product)
      const product = productsById.get(productId)
      if (!product) {
        continue
      }

      const availableThousandths = toScaledInt(product.quantity_on_hand, 3) ?? 0
      const requestedThousandths =
        requestedThousandthsByProduct.get(productId) ?? 0

      if (requestedThousandths > availableThousandths) {
        itemErrors[index].quantity =
          `Insufficient stock (${product.quantity_on_hand} available, ${formatThousandths(requestedThousandths)} requested).`
      }
    }
  }

  const hasRowErrors = itemErrors.some(
    (rowErrors) => Object.keys(rowErrors).length > 0,
  )
  if (hasRowErrors) {
    formError = 'Please check the highlighted line items.'
  }

  return { formError, itemErrors }
}

export function buildOrderPayload({
  contactField,
  contactId,
  items,
  priceField,
}) {
  return {
    [contactField]: contactId ? Number(contactId) : null,
    items: items.map((item) => ({
      product: Number(item.product),
      quantity: String(item.quantity).trim(),
      [priceField]: String(item[priceField]).trim(),
    })),
  }
}

export function computeOrderPreviewTotal(items, priceField) {
  let totalScaled = 0

  for (const item of items) {
    const qtyThousandths = toScaledInt(item.quantity, 3)
    const priceCents = toScaledInt(item[priceField], 2)
    if (qtyThousandths !== null && priceCents !== null) {
      totalScaled += qtyThousandths * priceCents
    }
  }

  return (totalScaled / 100000).toFixed(2)
}
