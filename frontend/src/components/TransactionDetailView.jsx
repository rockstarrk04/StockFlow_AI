import { useEffect, useState } from 'react'
import { Link, useLocation, useNavigate } from 'react-router-dom'
import { useAuth } from '../app/useAuth.js'
import { getApiErrorMessage } from '../services/api.js'
import StatusBanner from './StatusBanner.jsx'

const emptyDetailState = {
  error: '',
  key: null,
  record: null,
}

function formatDateTime(isoString) {
  if (!isoString) {
    return '—'
  }
  const date = new Date(isoString)
  return Number.isNaN(date.getTime()) ? isoString : date.toLocaleString()
}

export default function TransactionDetailView({
  apiClient,
  backLabel,
  contactLabel,
  contactNameField,
  emptyContactLabel,
  eyebrow,
  listPath,
  orderId,
  priceField,
  priceLabel,
  singularLabel,
}) {
  const location = useLocation()
  const navigate = useNavigate()
  const { activeBusinessId } = useAuth()
  const titleId = `${singularLabel.toLowerCase()}-detail-title`

  const [detailState, setDetailState] = useState(emptyDetailState)
  const [feedback, setFeedback] = useState(
    () => location.state?.feedback ?? null,
  )

  const requestKey = activeBusinessId ? `${activeBusinessId}|${orderId}` : null
  const isLoading = Boolean(requestKey) && detailState.key !== requestKey
  const record = activeBusinessId ? detailState.record : null
  const loadError = activeBusinessId ? detailState.error : ''

  useEffect(() => {
    if (location.state?.feedback) {
      navigate(location.pathname, { replace: true, state: null })
    }
  }, [location.pathname, location.state, navigate])

  useEffect(() => {
    if (!requestKey) {
      return undefined
    }

    const controller = new AbortController()

    apiClient
      .retrieve(activeBusinessId, orderId, { signal: controller.signal })
      .then((data) => {
        setDetailState({
          error: '',
          key: requestKey,
          record: data,
        })
      })
      .catch((error) => {
        if (error?.name === 'AbortError') {
          return
        }
        setDetailState({
          error: getApiErrorMessage(
            error,
            `Unable to load ${singularLabel.toLowerCase()} details.`,
          ),
          key: requestKey,
          record: null,
        })
      })

    return () => controller.abort()
  }, [activeBusinessId, apiClient, orderId, requestKey, singularLabel])

  if (!activeBusinessId) {
    return (
      <section className="dashboard-page">
        <section className="dashboard-empty-state" role="status">
          <h2>No business selected</h2>
          <p>
            Join or create a business before viewing{' '}
            {singularLabel.toLowerCase()} details.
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
          <h1 id={titleId}>
            {singularLabel} #{orderId}
          </h1>
          <p>
            Historical snapshot of line items, quantities, and unit values.
            Recorded transactions cannot be edited or deleted.
          </p>
        </div>
        <div className="table-actions">
          <Link className="secondary-button button-link" to="/products">
            View products
          </Link>
          <Link className="secondary-button button-link" to={listPath}>
            {backLabel}
          </Link>
        </div>
      </header>

      <StatusBanner
        message={feedback?.message}
        onDismiss={() => setFeedback(null)}
        variant={feedback?.variant}
      />
      <StatusBanner message={loadError} variant="error" />

      {isLoading ? (
        <section className="panel-card">
          <p className="loading-state" role="status">
            Loading {singularLabel.toLowerCase()} details...
          </p>
        </section>
      ) : record ? (
        <>
          <section className="panel-card">
            <dl className="detail-summary-grid">
              <div>
                <dt>{contactLabel}</dt>
                <dd>{record[contactNameField] || emptyContactLabel}</dd>
              </div>
              <div>
                <dt>Recorded at</dt>
                <dd>{formatDateTime(record.created_at)}</dd>
              </div>
              <div>
                <dt>Line items</dt>
                <dd>{record.item_count}</dd>
              </div>
              <div>
                <dt>Total amount</dt>
                <dd>{record.total_amount}</dd>
              </div>
            </dl>
          </section>

          <section className="panel-card" aria-label="Transaction items">
            <h2 className="panel-title">Line items</h2>
            <div className="table-scroll">
              <table className="data-table">
                <thead>
                  <tr>
                    <th scope="col">Product</th>
                    <th scope="col">SKU</th>
                    <th scope="col">Quantity</th>
                    <th scope="col">{priceLabel}</th>
                    <th scope="col">Line total</th>
                  </tr>
                </thead>
                <tbody>
                  {(record.items || []).map((item) => (
                    <tr key={item.id}>
                      <td className="table-primary-text">{item.product_name}</td>
                      <td className="mono-cell">{item.product_sku}</td>
                      <td>{item.quantity}</td>
                      <td>{item[priceField]}</td>
                      <td>{item.line_total}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </section>
        </>
      ) : null}
    </section>
  )
}
