import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { useAuth } from '../app/useAuth.js'
import { getApiErrorMessage } from '../services/api.js'
import PaginationControls from './PaginationControls.jsx'
import StatusBanner from './StatusBanner.jsx'

const emptyListState = {
  count: 0,
  error: '',
  hasNext: false,
  hasPrevious: false,
  items: [],
  key: null,
}

function formatDateTime(isoString) {
  if (!isoString) {
    return '—'
  }
  const date = new Date(isoString)
  return Number.isNaN(date.getTime()) ? isoString : date.toLocaleString()
}

export default function TransactionListView({
  apiClient,
  contactColumnLabel,
  contactNameField,
  description,
  detailBasePath,
  emptyContactLabel,
  eyebrow,
  newButtonLabel,
  newPath,
  pluralLabel,
  searchPlaceholder,
  singularLabel,
  title,
}) {
  const { activeBusinessId } = useAuth()
  const titleId = `${singularLabel.toLowerCase()}-list-title`

  const [listState, setListState] = useState(emptyListState)
  const [page, setPage] = useState(1)
  const [searchInput, setSearchInput] = useState('')
  const [appliedSearch, setAppliedSearch] = useState('')

  const requestKey = activeBusinessId
    ? `${activeBusinessId}|${page}|${appliedSearch}`
    : null
  const isLoading = Boolean(requestKey) && listState.key !== requestKey
  const transactions = activeBusinessId ? listState.items : []
  const count = activeBusinessId ? listState.count : 0
  const hasNext = activeBusinessId ? listState.hasNext : false
  const hasPrevious = activeBusinessId ? listState.hasPrevious : false
  const loadError = activeBusinessId ? listState.error : ''

  useEffect(() => {
    if (!requestKey) {
      return undefined
    }

    const controller = new AbortController()

    apiClient
      .list(
        activeBusinessId,
        {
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
            `Unable to load ${pluralLabel.toLowerCase()}. Please try again.`,
          ),
          hasNext: false,
          hasPrevious: false,
          items: [],
          key: requestKey,
        })
      })

    return () => controller.abort()
  }, [activeBusinessId, apiClient, appliedSearch, page, pluralLabel, requestKey])

  function handleSearchSubmit(event) {
    event.preventDefault()
    setPage(1)
    setAppliedSearch(searchInput.trim())
  }

  function handleClearSearch() {
    setSearchInput('')
    setAppliedSearch('')
    setPage(1)
  }

  if (!activeBusinessId) {
    return (
      <section className="dashboard-page">
        <section className="dashboard-empty-state" role="status">
          <h2>No business selected</h2>
          <p>
            Join or create a business before viewing {pluralLabel.toLowerCase()}.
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
        <Link className="primary-button button-link" to={newPath}>
          {newButtonLabel}
        </Link>
      </header>

      <section className="panel-card">
        <div className="toolbar">
          <form className="toolbar-search" onSubmit={handleSearchSubmit}>
            <label
              className="sr-only"
              htmlFor={`${singularLabel.toLowerCase()}-search`}
            >
              Search {pluralLabel.toLowerCase()}
            </label>
            <input
              id={`${singularLabel.toLowerCase()}-search`}
              onChange={(event) => setSearchInput(event.target.value)}
              placeholder={searchPlaceholder}
              type="search"
              value={searchInput}
            />
            <button className="secondary-button" type="submit">
              Search
            </button>
            {(searchInput || appliedSearch) && (
              <button
                className="secondary-button"
                onClick={handleClearSearch}
                type="button"
              >
                Clear
              </button>
            )}
          </form>
        </div>

        <StatusBanner message={loadError} variant="error" />

        {isLoading ? (
          <p className="loading-state" role="status">
            Loading {pluralLabel.toLowerCase()}...
          </p>
        ) : transactions.length === 0 ? (
          <div className="table-empty-state" role="status">
            <h3>No {pluralLabel.toLowerCase()} recorded</h3>
            <p>
              {appliedSearch
                ? `No ${pluralLabel.toLowerCase()} matched "${appliedSearch}".`
                : `Record your first ${singularLabel.toLowerCase()} to update stock and movement history.`}
            </p>
          </div>
        ) : (
          <div className="table-scroll">
            <table className="data-table">
              <thead>
                <tr>
                  <th scope="col">{singularLabel}</th>
                  <th scope="col">Date</th>
                  <th scope="col">{contactColumnLabel}</th>
                  <th scope="col">Items</th>
                  <th scope="col">Total</th>
                  <th scope="col">Actions</th>
                </tr>
              </thead>
              <tbody>
                {transactions.map((transaction) => (
                  <tr key={transaction.id}>
                    <td className="mono-cell">#{transaction.id}</td>
                    <td>{formatDateTime(transaction.created_at)}</td>
                    <td>
                      {transaction[contactNameField] || emptyContactLabel}
                    </td>
                    <td>{transaction.item_count}</td>
                    <td>{transaction.total_amount}</td>
                    <td>
                      <Link
                        className="secondary-button button-sm button-link"
                        to={`${detailBasePath}/${transaction.id}`}
                      >
                        View details
                      </Link>
                    </td>
                  </tr>
                ))}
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
    </section>
  )
}
