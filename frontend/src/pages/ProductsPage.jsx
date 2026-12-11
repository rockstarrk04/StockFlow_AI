import { useEffect, useMemo, useState } from 'react'
import { Link, useLocation, useNavigate } from 'react-router-dom'
import { useAuth } from '../app/useAuth.js'
import ConfirmDialog from '../components/ConfirmDialog.jsx'
import PaginationControls from '../components/PaginationControls.jsx'
import StatusBanner from '../components/StatusBanner.jsx'
import { getApiErrorMessage } from '../services/api.js'
import {
  listAllActiveCategories,
  productsApi,
} from '../services/inventory.js'

const emptyListState = {
  count: 0,
  error: '',
  hasNext: false,
  hasPrevious: false,
  items: [],
  key: null,
}

export default function ProductsPage() {
  const location = useLocation()
  const navigate = useNavigate()
  const { activeBusinessId, activeMembership, csrfToken } = useAuth()
  const isAdmin = activeMembership?.role === 'admin'

  const [listState, setListState] = useState(emptyListState)
  const [categories, setCategories] = useState([])
  const [page, setPage] = useState(1)
  const [reloadTick, setReloadTick] = useState(0)

  const [searchInput, setSearchInput] = useState('')
  const [appliedSearch, setAppliedSearch] = useState('')
  const [categoryFilter, setCategoryFilter] = useState('')
  const [archiveFilter, setArchiveFilter] = useState('false')

  const [archiveTarget, setArchiveTarget] = useState(null)
  const [isArchiving, setIsArchiving] = useState(false)
  const [feedback, setFeedback] = useState(
    () => location.state?.feedback ?? null,
  )

  const requestKey = activeBusinessId
    ? `${activeBusinessId}|${categoryFilter}|${archiveFilter}|${page}|${appliedSearch}|${reloadTick}`
    : null
  const isLoading = Boolean(requestKey) && listState.key !== requestKey
  const products = activeBusinessId ? listState.items : []
  const count = activeBusinessId ? listState.count : 0
  const hasNext = activeBusinessId ? listState.hasNext : false
  const hasPrevious = activeBusinessId ? listState.hasPrevious : false
  const loadError = activeBusinessId ? listState.error : ''

  useEffect(() => {
    if (location.state?.feedback) {
      navigate(location.pathname, { replace: true, state: null })
    }
  }, [location.pathname, location.state, navigate])

  useEffect(() => {
    if (!activeBusinessId) {
      return undefined
    }

    const controller = new AbortController()

    listAllActiveCategories(activeBusinessId, { signal: controller.signal })
      .then((loadedCategories) => {
        setCategories(loadedCategories)
      })
      .catch((error) => {
        if (error?.name === 'AbortError') {
          return
        }
        setCategories([])
      })

    return () => controller.abort()
  }, [activeBusinessId])

  useEffect(() => {
    if (!requestKey) {
      return undefined
    }

    const controller = new AbortController()

    productsApi
      .list(
        activeBusinessId,
        {
          category: categoryFilter,
          is_archived: archiveFilter,
          page,
          page_size: 20,
          search: appliedSearch,
        },
        { signal: controller.signal },
      )
      .then((data) => {
        setListState({
          count: data.count ?? 0,
          error: '',
          hasNext: Boolean(data.next),
          hasPrevious: Boolean(data.previous),
          items: data.results || [],
          key: requestKey,
        })
      })
      .catch((error) => {
        if (error?.name === 'AbortError') {
          return
        }
        setListState({
          count: 0,
          error: getApiErrorMessage(
            error,
            'Unable to load products. Please try again.',
          ),
          hasNext: false,
          hasPrevious: false,
          items: [],
          key: requestKey,
        })
      })

    return () => controller.abort()
  }, [
    activeBusinessId,
    appliedSearch,
    archiveFilter,
    categoryFilter,
    page,
    requestKey,
  ])

  const categoryNamesById = useMemo(() => {
    const map = new Map()
    for (const category of categories) {
      map.set(category.id, category.name)
    }
    return map
  }, [categories])

  function handleSearchSubmit(event) {
    event.preventDefault()
    setPage(1)
    setAppliedSearch(searchInput.trim())
  }

  function handleClearFilters() {
    setSearchInput('')
    setAppliedSearch('')
    setCategoryFilter('')
    setArchiveFilter('false')
    setPage(1)
  }

  async function handleConfirmArchive() {
    if (!archiveTarget) {
      return
    }

    setIsArchiving(true)
    setFeedback(null)

    try {
      await productsApi.archive(activeBusinessId, archiveTarget.id, csrfToken)
      const archivedName = archiveTarget.name
      setArchiveTarget(null)
      if (products.length === 1 && page > 1) {
        setPage((currentPage) => currentPage - 1)
      } else {
        setReloadTick((tick) => tick + 1)
      }
      setFeedback({
        variant: 'success',
        message: `Product "${archivedName}" was archived.`,
      })
    } catch (error) {
      setArchiveTarget(null)
      setFeedback({
        variant: 'error',
        message: getApiErrorMessage(error, 'Unable to archive product.'),
      })
    } finally {
      setIsArchiving(false)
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

  const hasActiveFilters = Boolean(
    appliedSearch || categoryFilter || archiveFilter !== 'false',
  )

  return (
    <section className="dashboard-page" aria-labelledby="products-page-title">
      <header className="dashboard-page-heading page-heading-row">
        <div>
          <p className="dashboard-eyebrow">INVENTORY</p>
          <h1 id="products-page-title">Products</h1>
          <p>
            Manage catalog items, pricing, and reorder thresholds. Stock
            quantities update only through purchases and sales.
          </p>
        </div>
        <Link className="primary-button button-link" to="/products/new">
          Add product
        </Link>
      </header>

      <StatusBanner
        message={feedback?.message}
        onDismiss={() => setFeedback(null)}
        variant={feedback?.variant}
      />

      <section className="panel-card">
        <div className="toolbar toolbar-wrap">
          <form className="toolbar-search" onSubmit={handleSearchSubmit}>
            <label className="sr-only" htmlFor="product-search">
              Search products
            </label>
            <input
              id="product-search"
              onChange={(event) => setSearchInput(event.target.value)}
              placeholder="Search by name, SKU, description, or category"
              type="search"
              value={searchInput}
            />
            <button className="secondary-button" type="submit">
              Search
            </button>
          </form>

          <div className="toolbar-filters">
            <label className="toolbar-filter" htmlFor="product-category-filter">
              <span>Category</span>
              <select
                id="product-category-filter"
                onChange={(event) => {
                  setCategoryFilter(event.target.value)
                  setPage(1)
                }}
                value={categoryFilter}
              >
                <option value="">All categories</option>
                {categories.map((category) => (
                  <option key={category.id} value={category.id}>
                    {category.name}
                  </option>
                ))}
              </select>
            </label>

            <label className="toolbar-filter" htmlFor="product-status-filter">
              <span>Status</span>
              <select
                id="product-status-filter"
                onChange={(event) => {
                  setArchiveFilter(event.target.value)
                  setPage(1)
                }}
                value={archiveFilter}
              >
                <option value="false">Active</option>
                <option value="true">Archived</option>
              </select>
            </label>

            {hasActiveFilters && (
              <button
                className="secondary-button"
                onClick={handleClearFilters}
                type="button"
              >
                Reset filters
              </button>
            )}
          </div>
        </div>

        <StatusBanner message={loadError} variant="error" />

        {isLoading ? (
          <p className="loading-state" role="status">
            Loading products...
          </p>
        ) : products.length === 0 ? (
          <div className="table-empty-state" role="status">
            <h3>No products found</h3>
            <p>
              {hasActiveFilters
                ? 'Try adjusting your search or filter selections.'
                : 'Add your first product to start building your catalog.'}
            </p>
          </div>
        ) : (
          <div className="table-scroll">
            <table className="data-table">
              <thead>
                <tr>
                  <th scope="col">Product</th>
                  <th scope="col">SKU</th>
                  <th scope="col">Category</th>
                  <th scope="col">Cost</th>
                  <th scope="col">Selling</th>
                  <th scope="col">Stock</th>
                  <th scope="col">Reorder</th>
                  <th scope="col">Status</th>
                  <th scope="col">Actions</th>
                </tr>
              </thead>
              <tbody>
                {products.map((product) => {
                  const categoryLabel =
                    product.category === null
                      ? 'Uncategorized'
                      : categoryNamesById.get(product.category) ||
                        `Category #${product.category}`
                  const isLowStock =
                    Number(product.quantity_on_hand) <=
                    Number(product.reorder_level)

                  return (
                    <tr key={product.id}>
                      <td>
                        <div className="table-primary-text">{product.name}</div>
                        {product.description && (
                          <div className="table-secondary-text">
                            {product.description}
                          </div>
                        )}
                      </td>
                      <td className="mono-cell">{product.sku}</td>
                      <td>{categoryLabel}</td>
                      <td>{product.cost_price}</td>
                      <td>{product.selling_price}</td>
                      <td>
                        <span>{product.quantity_on_hand}</span>
                        {!product.is_archived && isLowStock && (
                          <span className="status-pill status-pill-warn">
                            Low
                          </span>
                        )}
                      </td>
                      <td>{product.reorder_level}</td>
                      <td>
                        <span
                          className={
                            product.is_archived
                              ? 'status-pill status-pill-archived'
                              : 'status-pill status-pill-active'
                          }
                        >
                          {product.is_archived ? 'Archived' : 'Active'}
                        </span>
                      </td>
                      <td>
                        <div className="table-actions">
                          <Link
                            className="secondary-button button-sm button-link"
                            to={`/products/${product.id}/edit`}
                          >
                            Edit
                          </Link>
                          {isAdmin && !product.is_archived && (
                            <button
                              className="danger-outline-button button-sm"
                              onClick={() => setArchiveTarget(product)}
                              type="button"
                            >
                              Archive
                            </button>
                          )}
                        </div>
                      </td>
                    </tr>
                  )
                })}
              </tbody>
            </table>
          </div>
        )}

        <PaginationControls
          count={count}
          hasNext={hasNext}
          hasPrevious={hasPrevious}
          isLoading={isLoading}
          onPageChange={setPage}
          page={page}
        />
      </section>

      <ConfirmDialog
        confirmLabel="Archive product"
        isOpen={Boolean(archiveTarget)}
        isSubmitting={isArchiving}
        message={
          archiveTarget
            ? `Archive "${archiveTarget.name}" (${archiveTarget.sku})? Archived products cannot be included in new purchases or sales.`
            : ''
        }
        onCancel={() => setArchiveTarget(null)}
        onConfirm={handleConfirmArchive}
        title="Archive product?"
      />
    </section>
  )
}
