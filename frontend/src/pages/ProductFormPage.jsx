import { useEffect, useState } from 'react'
import { Link, useNavigate, useParams } from 'react-router-dom'
import { useAuth } from '../app/useAuth.js'
import FormField from '../components/FormField.jsx'
import StatusBanner from '../components/StatusBanner.jsx'
import { getApiErrorMessage, getApiFieldError } from '../services/api.js'
import {
  categoriesApi,
  listAllActiveCategories,
  productsApi,
} from '../services/inventory.js'
import {
  buildProductPayload,
  validateProductForm,
} from '../utils/validation.js'

const emptyProductValues = {
  category: '',
  cost_price: '0.00',
  description: '',
  name: '',
  reorder_level: '0.000',
  selling_price: '0.00',
  sku: '',
}

const serverFieldNames = [
  'name',
  'sku',
  'category',
  'description',
  'cost_price',
  'selling_price',
  'reorder_level',
]

export default function ProductFormPage() {
  const { productId } = useParams()
  const isEditMode = Boolean(productId)
  const navigate = useNavigate()
  const { activeBusinessId, csrfToken } = useAuth()

  const [values, setValues] = useState(emptyProductValues)
  const [categories, setCategories] = useState([])
  const [quantityOnHand, setQuantityOnHand] = useState(null)
  const [isArchivedProduct, setIsArchivedProduct] = useState(false)
  const [loadedKey, setLoadedKey] = useState(null)
  const [loadError, setLoadError] = useState('')
  const [isSubmitting, setIsSubmitting] = useState(false)
  const [formError, setFormError] = useState('')
  const [fieldErrors, setFieldErrors] = useState({})

  const requestKey = activeBusinessId
    ? `${activeBusinessId}|${productId || 'new'}`
    : null
  const isLoading = Boolean(requestKey) && loadedKey !== requestKey

  useEffect(() => {
    if (!requestKey) {
      return undefined
    }

    const controller = new AbortController()

    async function loadFormContext() {
      const activeCategories = await listAllActiveCategories(activeBusinessId, {
        signal: controller.signal,
      })

      if (!isEditMode) {
        setCategories(activeCategories)
        setValues(emptyProductValues)
        setQuantityOnHand(null)
        setIsArchivedProduct(false)
        setLoadError('')
        setFormError('')
        setFieldErrors({})
        setLoadedKey(requestKey)
        return
      }

      const product = await productsApi.retrieve(activeBusinessId, productId, {
        signal: controller.signal,
      })

      let availableCategories = activeCategories
      if (
        product.category !== null &&
        !activeCategories.some((category) => category.id === product.category)
      ) {
        try {
          const currentCategory = await categoriesApi.retrieve(
            activeBusinessId,
            product.category,
            { signal: controller.signal },
          )
          availableCategories = [
            ...activeCategories,
            {
              ...currentCategory,
              name: `${currentCategory.name} (Archived)`,
            },
          ]
        } catch (error) {
          if (error?.name === 'AbortError') {
            throw error
          }
        }
      }

      setCategories(availableCategories)
      setValues({
        category: product.category === null ? '' : String(product.category),
        cost_price: String(product.cost_price ?? '0.00'),
        description: product.description ?? '',
        name: product.name ?? '',
        reorder_level: String(product.reorder_level ?? '0.000'),
        selling_price: String(product.selling_price ?? '0.00'),
        sku: product.sku ?? '',
      })
      setQuantityOnHand(product.quantity_on_hand ?? '0.000')
      setIsArchivedProduct(Boolean(product.is_archived))
      setLoadError('')
      setFormError('')
      setFieldErrors({})
      setLoadedKey(requestKey)
    }

    loadFormContext().catch((error) => {
      if (error?.name === 'AbortError') {
        return
      }
      setLoadError(
        getApiErrorMessage(error, 'Unable to load product details.'),
      )
      setLoadedKey(requestKey)
    })

    return () => controller.abort()
  }, [activeBusinessId, isEditMode, productId, requestKey])

  function handleFieldChange(field) {
    return (event) => {
      const nextValue = event.target.value
      setValues((currentValues) => ({
        ...currentValues,
        [field]: nextValue,
      }))
      if (fieldErrors[field]) {
        setFieldErrors((currentErrors) => ({
          ...currentErrors,
          [field]: '',
        }))
      }
      if (formError) {
        setFormError('')
      }
    }
  }

  async function handleSubmit(event) {
    event.preventDefault()

    const validationErrors = validateProductForm(values)
    if (Object.keys(validationErrors).length > 0) {
      setFieldErrors(validationErrors)
      setFormError('Please check the highlighted fields.')
      return
    }

    setIsSubmitting(true)
    setFormError('')
    setFieldErrors({})

    const payload = buildProductPayload(values)

    try {
      const savedProduct = isEditMode
        ? await productsApi.update(
            activeBusinessId,
            productId,
            payload,
            csrfToken,
          )
        : await productsApi.create(activeBusinessId, payload, csrfToken)

      navigate('/products', {
        replace: true,
        state: {
          feedback: {
            variant: 'success',
            message: isEditMode
              ? `Product "${savedProduct.name}" was updated.`
              : `Product "${savedProduct.name}" was created.`,
          },
        },
      })
    } catch (error) {
      const apiFieldErrors = {}
      for (const field of serverFieldNames) {
        const message = getApiFieldError(error, field)
        if (message) {
          apiFieldErrors[field] = message
        }
      }
      setFieldErrors(apiFieldErrors)
      setFormError(
        Object.keys(apiFieldErrors).length > 0
          ? 'Please check the highlighted fields.'
          : getApiErrorMessage(error, 'Unable to save product.'),
      )
    } finally {
      setIsSubmitting(false)
    }
  }

  if (!activeBusinessId) {
    return (
      <section className="dashboard-page">
        <section className="dashboard-empty-state" role="status">
          <h2>No business selected</h2>
          <p>Join or create a business before managing products.</p>
        </section>
      </section>
    )
  }

  return (
    <section className="dashboard-page" aria-labelledby="product-form-title">
      <header className="dashboard-page-heading page-heading-row">
        <div>
          <p className="dashboard-eyebrow">INVENTORY</p>
          <h1 id="product-form-title">
            {isEditMode ? 'Edit product' : 'Add product'}
          </h1>
          <p>
            {isEditMode
              ? 'Update catalog details, pricing, and reorder threshold.'
              : 'Create a new product in your active business catalog.'}
          </p>
        </div>
        <Link className="secondary-button button-link" to="/products">
          Back to products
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
            Loading product form...
          </p>
        </section>
      ) : loadError ? null : (
        <section className="panel-card form-card">
          {isEditMode && (
            <div className="readonly-stock-summary" role="note">
              <div>
                <strong>Current stock on hand:</strong>{' '}
                <span>{quantityOnHand}</span>
              </div>
              <p>
                Stock quantity is read-only here and updates automatically when
                purchases or sales are recorded.
                {isArchivedProduct ? ' This product is currently archived.' : ''}
              </p>
            </div>
          )}

          <form className="form-stack" onSubmit={handleSubmit} noValidate>
            <div className="form-grid">
              <FormField
                disabled={isSubmitting}
                error={fieldErrors.name}
                id="product-name"
                label="Product name"
                maxLength={255}
                name="name"
                onChange={handleFieldChange('name')}
                placeholder="e.g., Whole Milk 1L"
                required
                value={values.name}
              />
              <FormField
                disabled={isSubmitting}
                error={fieldErrors.sku}
                hint="Unique within the selected business."
                id="product-sku"
                label="SKU"
                maxLength={100}
                name="sku"
                onChange={handleFieldChange('sku')}
                placeholder="e.g., MILK-001"
                required
                value={values.sku}
              />
            </div>

            <FormField
              as="select"
              disabled={isSubmitting}
              error={fieldErrors.category}
              id="product-category"
              label="Category (optional)"
              name="category"
              onChange={handleFieldChange('category')}
              value={values.category}
            >
              <option value="">Uncategorized</option>
              {categories.map((category) => (
                <option key={category.id} value={category.id}>
                  {category.name}
                </option>
              ))}
            </FormField>

            <FormField
              as="textarea"
              disabled={isSubmitting}
              error={fieldErrors.description}
              id="product-description"
              label="Description (optional)"
              name="description"
              onChange={handleFieldChange('description')}
              placeholder="Optional notes about size, unit, or brand"
              rows={3}
              value={values.description}
            />

            <div className="form-grid form-grid-three">
              <FormField
                disabled={isSubmitting}
                error={fieldErrors.cost_price}
                id="product-cost-price"
                label="Cost price"
                min="0"
                name="cost_price"
                onChange={handleFieldChange('cost_price')}
                step="0.01"
                type="number"
                value={values.cost_price}
              />
              <FormField
                disabled={isSubmitting}
                error={fieldErrors.selling_price}
                id="product-selling-price"
                label="Selling price"
                min="0"
                name="selling_price"
                onChange={handleFieldChange('selling_price')}
                step="0.01"
                type="number"
                value={values.selling_price}
              />
              <FormField
                disabled={isSubmitting}
                error={fieldErrors.reorder_level}
                hint="Up to 3 decimal places."
                id="product-reorder-level"
                label="Reorder level"
                min="0"
                name="reorder_level"
                onChange={handleFieldChange('reorder_level')}
                step="0.001"
                type="number"
                value={values.reorder_level}
              />
            </div>

            <div className="form-actions">
              <Link className="secondary-button button-link" to="/products">
                Cancel
              </Link>
              <button
                className="primary-button"
                disabled={isSubmitting}
                type="submit"
              >
                {isSubmitting
                  ? 'Saving...'
                  : isEditMode
                    ? 'Save changes'
                    : 'Create product'}
              </button>
            </div>
          </form>
        </section>
      )}
    </section>
  )
}
