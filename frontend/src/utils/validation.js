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
