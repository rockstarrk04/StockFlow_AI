import { useEffect, useMemo, useRef, useState } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import { useAuth } from '../app/useAuth.js'
import { ApiError, getApiErrorMessage, getApiFieldError } from '../services/api.js'
import { listAllActiveProducts } from '../services/inventory.js'
import {
  buildOrderPayload,
  computeOrderPreviewTotal,
  toScaledInt,
  validateOrderForm,
} from '../utils/validation.js'
import FormField from './FormField.jsx'
import StatusBanner from './StatusBanner.jsx'

function createBlankLineItem(rowId, priceField) {
  return {
    product: '',
    quantity: '',
    rowId,
    [priceField]: '',
  }
}

function extractApiItemErrorMessage(error) {
  if (!(error instanceof ApiError) || !error.data || typeof error.data !== 'object') {
    return ''
  }

  const itemsError = error.data.items
  if (typeof itemsError === 'string') {
    return itemsError
  }
  if (Array.isArray(itemsError)) {
    const stringMessages = itemsError.filter((entry) => typeof entry === 'string')
    if (stringMessages.length > 0) {
      return stringMessages.join(' ')
    }
  }
  return ''
}

function extractApiRowErrors(error, priceField) {
  if (!(error instanceof ApiError) || !error.data || typeof error.data !== 'object') {
    return []
  }

  const itemsError = error.data.items
  if (!Array.isArray(itemsError)) {
    return []
  }

  return itemsError.map((entry) => {
    if (!entry || typeof entry !== 'object') {
      return {}
    }

    const rowErrors = {}
    for (const field of ['product', 'quantity', priceField]) {
      const value = entry[field]
      if (typeof value === 'string') {
        rowErrors[field] = value
      } else if (Array.isArray(value)) {
        rowErrors[field] = value.filter((msg) => typeof msg === 'string').join(' ')
      }
    }
    return rowErrors
  })
}

export default function TransactionFormView({
  apiClient,
  backLabel,
  contactField,
  contactLabel,
  description,
  detailBasePath,
  emptyContactOption,
  eyebrow,
  isSale,
  listPath,
  loadContacts,
  priceField,
  priceLabel,
  singularLabel,
  submitLabel,
  title,
}) {
  const navigate = useNavigate()
  const { activeBusinessId, csrfToken } = useAuth()
  const nextRowId = useRef(2)
  const titleId = `${singularLabel.toLowerCase()}-form-title`

  const [formState, setFormState] = useState({
    contacts: [],
    error: '',
    key: null,
    products: [],
  })
  const [contactId, setContactId] = useState('')
  const [items, setItems] = useState(() => [createBlankLineItem(1, priceField)])
  const [contactError, setContactError] = useState('')
  const [itemErrors, setItemErrors] = useState([])
  const [formError, setFormError] = useState('')
  const [isSubmitting, setIsSubmitting] = useState(false)

  const requestKey = activeBusinessId ? `${activeBusinessId}` : null
  const isLoading = Boolean(requestKey) && formState.key !== requestKey
  const products = useMemo(
    () => (activeBusinessId ? formState.products : []),
    [activeBusinessId, formState.products],
  )
  const contacts = activeBusinessId ? formState.contacts : []
  const loadError = activeBusinessId ? formState.error : ''

  useEffect(() => {
    if (!requestKey) {
      return undefined
    }

    const controller = new AbortController()

    Promise.all([
      listAllActiveProducts(activeBusinessId, { signal: controller.signal }),
      loadContacts(activeBusinessId, { signal: controller.signal }),
    ])
      .then(([loadedProducts, loadedContacts]) => {
        setFormState({
          contacts: loadedContacts,
          error: '',
          key: requestKey,
          products: loadedProducts,
        })
      })
      .catch((error) => {
        if (error?.name === 'AbortError') {
          return
        }
        setFormState({
          contacts: [],
          error: getApiErrorMessage(
            error,
            `Unable to load products and ${contactLabel.toLowerCase()}.`,
          ),
          key: requestKey,
          products: [],
        })
      })

    return () => controller.abort()
  }, [activeBusinessId, contactLabel, loadContacts, requestKey])

  const productsById = useMemo(() => {
    const map = new Map()
    for (const product of products) {
      map.set(product.id, product)
    }
    return map
  }, [products])

  const previewTotal = useMemo(
    () => computeOrderPreviewTotal(items, priceField),
    [items, priceField],
  )

  function handleAddLineItem() {
    const rowId = nextRowId.current
    nextRowId.current += 1
    setItems((currentItems) => [
      ...currentItems,
      createBlankLineItem(rowId, priceField),
    ])
    setFormError('')
  }

  function handleRemoveLineItem(index) {
    if (items.length <= 1) {
      return
    }
    setItems((currentItems) =>
      currentItems.filter((_, itemIndex) => itemIndex !== index),
    )
    setItemErrors((currentErrors) =>
      currentErrors.filter((_, itemIndex) => itemIndex !== index),
    )
    setFormError('')
  }

  function handleItemChange(index, field, value) {
    setItems((currentItems) =>
      currentItems.map((item, itemIndex) =>
        itemIndex === index ? { ...item, [field]: value } : item,
      ),
    )
    setItemErrors((currentErrors) =>
      currentErrors.map((rowError, itemIndex) =>
        itemIndex === index ? { ...rowError, [field]: '' } : rowError,
      ),
    )
    if (formError) {
      setFormError('')
    }
  }

  async function handleSubmit(event) {
    event.preventDefault()

    const validation = validateOrderForm({
      isSale,
      items,
      priceField,
      priceLabel,
      productsById,
    })
    if (validation.formError) {
      setItemErrors(validation.itemErrors)
      setFormError(validation.formError)
      return
    }

    setIsSubmitting(true)
    setContactError('')
    setItemErrors([])
    setFormError('')

    const payload = buildOrderPayload({
      contactField,
      contactId,
      items,
      priceField,
    })

    try {
      const created = await apiClient.create(
        activeBusinessId,
        payload,
        csrfToken,
      )
      navigate(`${detailBasePath}/${created.id}`, {
        replace: true,
        state: {
          feedback: {
            variant: 'success',
            message: `${singularLabel} #${created.id} was recorded and inventory stock was updated.`,
          },
        },
      })
    } catch (error) {
      const apiContactError = getApiFieldError(error, contactField)
      const apiItemsBanner = extractApiItemErrorMessage(error)
      const apiRowErrors = extractApiRowErrors(error, priceField)

      setContactError(apiContactError)
      setItemErrors(apiRowErrors)
      setFormError(
        apiItemsBanner ||
          (apiContactError || apiRowErrors.some((row) => Object.keys(row).length > 0)
            ? 'Please check the highlighted fields.'
            : getApiErrorMessage(
                error,
                `Unable to record ${singularLabel.toLowerCase()}.`,
              )),
      )

      if (error instanceof ApiError && error.status === 400) {
        listAllActiveProducts(activeBusinessId)
          .then((refreshedProducts) => {
            setFormState((currentState) => ({
              ...currentState,
              products: refreshedProducts,
            }))
          })
          .catch(() => {})
      }
    } finally {
      setIsSubmitting(false)
    }
  }

  if (!activeBusinessId) {
    return (
      <section className="dashboard-page">
        <section className="dashboard-empty-state" role="status">
          <h2>No business selected</h2>
          <p>
            Join or create a business before recording{' '}
            {singularLabel.toLowerCase()}s.
          </p>
        </section>
      </section>
    )
  }

  return (
    <section className="dashboard-page" aria-labelledby={titleId}>
      <header className="dashboard-page-heading page-heading-row">
        <div>
          <p className="dashboard-eyebrow">{eyebrow}</p>
          <h1 id={titleId}>{title}</h1>
          <p>{description}</p>
        </div>
        <Link className="secondary-button button-link" to={listPath}>
          {backLabel}
        </Link>
      </header>

      <StatusBanner message={loadError} variant="error" />
      <StatusBanner
        message={formError}
        onDismiss={() => setFormError('')}
        variant="error"
      />

      {isLoading ? (
        <section className="panel-card">
          <p className="loading-state" role="status">
            Loading active products and contacts...
          </p>
        </section>
      ) : loadError ? null : products.length === 0 ? (
        <section className="panel-card">
          <div className="table-empty-state" role="status">
            <h3>No active products available</h3>
            <p>
              Add at least one active product before recording a{' '}
              {singularLabel.toLowerCase()}.
            </p>
            <div className="empty-state-action">
              <Link className="primary-button button-link" to="/products/new">
                Add product
              </Link>
            </div>
          </div>
        </section>
      ) : (
        <section className="panel-card">
          <form className="form-stack" onSubmit={handleSubmit} noValidate>
            <FormField
              as="select"
              disabled={isSubmitting}
              error={contactError}
              id={`${singularLabel.toLowerCase()}-contact`}
              label={contactLabel}
              name={contactField}
              onChange={(event) => {
                setContactId(event.target.value)
                if (contactError) {
                  setContactError('')
                }
              }}
              value={contactId}
            >
              <option value="">{emptyContactOption}</option>
              {contacts.map((contact) => (
                <option key={contact.id} value={contact.id}>
                  {contact.name}
                </option>
              ))}
            </FormField>

            <div className="order-items-header">
              <h2 className="panel-title">Line items</h2>
              <button
                className="secondary-button button-sm"
                disabled={isSubmitting}
                onClick={handleAddLineItem}
                type="button"
              >
                Add item
              </button>
            </div>

            <div className="order-items-list">
              {items.map((item, index) => {
                const selectedProduct = item.product
                  ? productsById.get(Number(item.product))
                  : null
                const rowError = itemErrors[index] || {}
                const qtyThousandths = toScaledInt(item.quantity, 3)
                const priceCents = toScaledInt(item[priceField], 2)
                const lineSubtotal =
                  qtyThousandths !== null && priceCents !== null
                    ? ((qtyThousandths * priceCents) / 100000).toFixed(2)
                    : '0.00'
                const isOutOfStock =
                  isSale &&
                  selectedProduct &&
                  (toScaledInt(selectedProduct.quantity_on_hand, 3) ?? 0) <= 0

                return (
                  <div className="order-item-row" key={item.rowId}>
                    <div className="order-item-row-header">
                      <span className="order-item-label">Item {index + 1}</span>
                      <div className="order-item-meta">
                        <span className="order-item-subtotal">
                          Subtotal: {lineSubtotal}
                        </span>
                        <button
                          className="danger-outline-button button-sm"
                          disabled={isSubmitting || items.length <= 1}
                          onClick={() => handleRemoveLineItem(index)}
                          type="button"
                        >
                          Remove
                        </button>
                      </div>
                    </div>

                    <div className="order-item-fields">
                      <FormField
                        as="select"
                        disabled={isSubmitting}
                        error={rowError.product}
                        hint={
                          selectedProduct
                            ? `Available stock: ${selectedProduct.quantity_on_hand}${isOutOfStock ? ' (Out of stock)' : ''}`
                            : 'Select a product to view available stock.'
                        }
                        id={`order-item-product-${item.rowId}`}
                        label="Product"
                        name={`items[${index}].product`}
                        onChange={(event) =>
                          handleItemChange(index, 'product', event.target.value)
                        }
                        required
                        value={item.product}
                      >
                        <option value="">Select a product</option>
                        {products.map((product) => (
                          <option key={product.id} value={product.id}>
                            {product.name} ({product.sku}) — Stock:{' '}
                            {product.quantity_on_hand}
                          </option>
                        ))}
                      </FormField>

                      <FormField
                        disabled={isSubmitting}
                        error={rowError.quantity}
                        id={`order-item-qty-${item.rowId}`}
                        label="Quantity"
                        min="0.001"
                        name={`items[${index}].quantity`}
                        onChange={(event) =>
                          handleItemChange(index, 'quantity', event.target.value)
                        }
                        placeholder="0.000"
                        required
                        step="0.001"
                        type="number"
                        value={item.quantity}
                      />

                      <FormField
                        disabled={isSubmitting}
                        error={rowError[priceField]}
                        id={`order-item-price-${item.rowId}`}
                        label={priceLabel}
                        min="0"
                        name={`items[${index}].${priceField}`}
                        onChange={(event) =>
                          handleItemChange(
                            index,
                            priceField,
                            event.target.value,
                          )
                        }
                        placeholder="0.00"
                        required
                        step="0.01"
                        type="number"
                        value={item[priceField]}
                      />
                    </div>
                  </div>
                )
              })}
            </div>

            <div className="order-summary-footer">
              <div className="order-total-display">
                <span>Estimated total</span>
                <strong>{previewTotal}</strong>
              </div>
              <div className="form-actions">
                <Link className="secondary-button button-link" to={listPath}>
                  Cancel
                </Link>
                <button
                  className="primary-button"
                  disabled={isSubmitting}
                  type="submit"
                >
                  {isSubmitting ? 'Submitting...' : submitLabel}
                </button>
              </div>
            </div>
          </form>
        </section>
      )}
    </section>
  )
}
