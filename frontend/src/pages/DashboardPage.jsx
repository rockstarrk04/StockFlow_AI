import { useEffect, useMemo, useState } from 'react'
import { Link } from 'react-router-dom'
import {
  Bar,
  BarChart,
  CartesianGrid,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts'
import { useAuth } from '../app/useAuth.js'
import StatusBanner from '../components/StatusBanner.jsx'
import { getDashboardAnalytics } from '../services/analytics.js'
import { getApiErrorMessage } from '../services/api.js'

const emptyDashboardState = {
  data: null,
  error: '',
  key: null,
}

function isoDaysAgo(daysAgo) {
  const date = new Date()
  date.setDate(date.getDate() - daysAgo)
  const year = date.getFullYear()
  const month = String(date.getMonth() + 1).padStart(2, '0')
  const day = String(date.getDate()).padStart(2, '0')
  return `${year}-${month}-${day}`
}

export default function DashboardPage() {
  const { activeBusinessId, activeMembership } = useAuth()
  const isAdmin = activeMembership?.role === 'admin'

  const [startInput, setStartInput] = useState('')
  const [endInput, setEndInput] = useState('')
  const [appliedRange, setAppliedRange] = useState({ start: '', end: '' })
  const [rangeError, setRangeError] = useState('')
  const [dashboardState, setDashboardState] = useState(emptyDashboardState)

  const requestKey =
    activeBusinessId && isAdmin
      ? `${activeBusinessId}|${appliedRange.start}|${appliedRange.end}`
      : null
  const isLoading = Boolean(requestKey) && dashboardState.key !== requestKey
  const data = requestKey ? dashboardState.data : null
  const loadError = requestKey ? dashboardState.error : ''

  useEffect(() => {
    if (!requestKey) {
      return undefined
    }

    const controller = new AbortController()

    getDashboardAnalytics(
      activeBusinessId,
      {
        end_date: appliedRange.end,
        start_date: appliedRange.start,
      },
      { signal: controller.signal },
    )
      .then((response) => {
        setDashboardState({
          data: response,
          error: '',
          key: requestKey,
        })
      })
      .catch((error) => {
        if (error?.name === 'AbortError') {
          return
        }
        setDashboardState({
          data: null,
          error: getApiErrorMessage(
            error,
            'Unable to load dashboard analytics. Please try again.',
          ),
          key: requestKey,
        })
      })

    return () => controller.abort()
  }, [activeBusinessId, appliedRange.end, appliedRange.start, requestKey])

  const salesChartData = useMemo(
    () =>
      (data?.sales_by_date || []).map((row) => ({
        date: row.date,
        revenue: Number(row.revenue),
        sales_count: row.sales_count,
      })),
    [data],
  )

  const categoryChartData = useMemo(
    () =>
      (data?.stock_by_category || []).map((row) => ({
        category_name: row.category_name,
        stock_value: Number(row.stock_value),
      })),
    [data],
  )

  function handleApplyDates(event) {
    event.preventDefault()
    if (startInput && endInput && startInput > endInput) {
      setRangeError('End date must be on or after start date.')
      return
    }
    setRangeError('')
    setAppliedRange({ start: startInput, end: endInput })
  }

  function applyPreset(daysAgo) {
    setRangeError('')
    if (daysAgo === null) {
      setStartInput('')
      setEndInput('')
      setAppliedRange({ start: '', end: '' })
      return
    }
    const start = isoDaysAgo(daysAgo)
    const end = isoDaysAgo(0)
    setStartInput(start)
    setEndInput(end)
    setAppliedRange({ start, end })
  }

  if (!activeBusinessId) {
    return (
      <section className="dashboard-page">
        <section className="dashboard-empty-state" role="status">
          <h2>No business selected</h2>
          <p>Select or create a business to view your workspace.</p>
        </section>
      </section>
    )
  }

  if (!isAdmin) {
    return (
      <section className="dashboard-page" aria-labelledby="dashboard-title">
        <header className="dashboard-page-heading">
          <p className="dashboard-eyebrow">WORKSPACE</p>
          <h1 id="dashboard-title">Staff workspace</h1>
          <p>
            Active business: <strong>{activeMembership?.business_name}</strong>.
            Use the navigation links below to manage inventory and record
            transactions.
          </p>
        </header>
        <section className="panel-card">
          <h2 className="panel-title">Quick actions</h2>
          <div className="table-actions">
            <Link className="primary-button button-link" to="/sales/new">
              Record sale
            </Link>
            <Link className="secondary-button button-link" to="/purchases/new">
              Record purchase
            </Link>
            <Link className="secondary-button button-link" to="/products">
              View products
            </Link>
          </div>
          <p className="table-secondary-text staff-note">
            Financial analytics and CSV reports are available to business Admins
            only.
          </p>
        </section>
      </section>
    )
  }

  return (
    <section className="dashboard-page" aria-labelledby="dashboard-title">
      <header className="dashboard-page-heading page-heading-row">
        <div>
          <p className="dashboard-eyebrow">ANALYTICS</p>
          <h1 id="dashboard-title">Dashboard</h1>
          <p>
            Real-time inventory valuation, low-stock alerts, and sales summaries
            for <strong>{activeMembership?.business_name}</strong>.
          </p>
        </div>
        <Link className="secondary-button button-link" to="/reports">
          Open reports & CSV
        </Link>
      </header>

      <section className="panel-card">
        <form className="toolbar toolbar-wrap" onSubmit={handleApplyDates}>
          <div className="toolbar-filters">
            <label className="toolbar-filter" htmlFor="dash-start-date">
              <span>From</span>
              <input
                id="dash-start-date"
                onChange={(event) => setStartInput(event.target.value)}
                type="date"
                value={startInput}
              />
            </label>
            <label className="toolbar-filter" htmlFor="dash-end-date">
              <span>To</span>
              <input
                id="dash-end-date"
                onChange={(event) => setEndInput(event.target.value)}
                type="date"
                value={endInput}
              />
            </label>
            <button className="primary-button button-sm" type="submit">
              Apply
            </button>
          </div>

          <div className="table-actions">
            <button
              className="secondary-button button-sm"
              onClick={() => applyPreset(null)}
              type="button"
            >
              All time
            </button>
            <button
              className="secondary-button button-sm"
              onClick={() => applyPreset(6)}
              type="button"
            >
              Last 7 days
            </button>
            <button
              className="secondary-button button-sm"
              onClick={() => applyPreset(29)}
              type="button"
            >
              Last 30 days
            </button>
          </div>
        </form>
        <StatusBanner message={rangeError} variant="error" />
      </section>

      <StatusBanner message={loadError} variant="error" />

      {isLoading ? (
        <section className="panel-card">
          <p className="loading-state" role="status">
            Loading dashboard analytics...
          </p>
        </section>
      ) : data ? (
        <>
          <section className="kpi-grid" aria-label="Key metrics">
            <article className="kpi-card">
              <p className="kpi-label">Total products</p>
              <p className="kpi-value">{data.total_products}</p>
              <p className="kpi-meta">Active catalog items</p>
            </article>
            <article className="kpi-card">
              <p className="kpi-label">Total stock value (cost)</p>
              <p className="kpi-value">{data.total_stock_value}</p>
              <p className="kpi-meta">Quantity on hand × cost price</p>
            </article>
            <article className="kpi-card">
              <p className="kpi-label">Sales revenue</p>
              <p className="kpi-value">{data.total_sales_revenue}</p>
              <p className="kpi-meta">
                {data.total_sales_count} sales · {data.total_units_sold} units
              </p>
            </article>
            <article
              className={
                data.low_stock_count > 0 ? 'kpi-card kpi-card-warn' : 'kpi-card'
              }
            >
              <p className="kpi-label">Low-stock products</p>
              <p className="kpi-value">{data.low_stock_count}</p>
              <p className="kpi-meta">At or below reorder level</p>
            </article>
          </section>

          <section className="charts-grid">
            <article className="panel-card chart-panel">
              <h2 className="panel-title">Sales revenue by date</h2>
              {salesChartData.length === 0 ? (
                <p className="table-empty-state">
                  No sales recorded for the selected period.
                </p>
              ) : (
                <div className="chart-container">
                  <ResponsiveContainer width="100%" height={260}>
                    <BarChart data={salesChartData}>
                      <CartesianGrid strokeDasharray="3 3" stroke="#e6ebf2" />
                      <XAxis dataKey="date" tick={{ fontSize: 12 }} />
                      <YAxis tick={{ fontSize: 12 }} />
                      <Tooltip />
                      <Bar dataKey="revenue" fill="#2458a6" name="Revenue" />
                    </BarChart>
                  </ResponsiveContainer>
                </div>
              )}
            </article>

            <article className="panel-card chart-panel">
              <h2 className="panel-title">Stock value by category (cost)</h2>
              {categoryChartData.length === 0 ? (
                <p className="table-empty-state">
                  No active inventory to chart yet.
                </p>
              ) : (
                <div className="chart-container">
                  <ResponsiveContainer width="100%" height={260}>
                    <BarChart data={categoryChartData}>
                      <CartesianGrid strokeDasharray="3 3" stroke="#e6ebf2" />
                      <XAxis dataKey="category_name" tick={{ fontSize: 12 }} />
                      <YAxis tick={{ fontSize: 12 }} />
                      <Tooltip />
                      <Bar
                        dataKey="stock_value"
                        fill="#0f766e"
                        name="Stock value"
                      />
                    </BarChart>
                  </ResponsiveContainer>
                </div>
              )}
            </article>
          </section>

          <section className="charts-grid">
            <article className="panel-card">
              <h2 className="panel-title">Top-selling products</h2>
              {data.top_selling_products.length === 0 ? (
                <p className="table-empty-state">
                  No product sales recorded yet.
                </p>
              ) : (
                <div className="table-scroll">
                  <table className="data-table">
                    <thead>
                      <tr>
                        <th scope="col">Product</th>
                        <th scope="col">SKU</th>
                        <th scope="col">Units sold</th>
                        <th scope="col">Revenue</th>
                      </tr>
                    </thead>
                    <tbody>
                      {data.top_selling_products.map((item) => (
                        <tr key={item.product_id}>
                          <td className="table-primary-text">{item.name}</td>
                          <td className="mono-cell">{item.sku}</td>
                          <td>{item.units_sold}</td>
                          <td>{item.revenue}</td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              )}
            </article>

            <article className="panel-card">
              <h2 className="panel-title">Low-stock watchlist</h2>
              {data.low_stock_products.length === 0 ? (
                <p className="table-empty-state">
                  All active products are above their reorder levels.
                </p>
              ) : (
                <div className="table-scroll">
                  <table className="data-table">
                    <thead>
                      <tr>
                        <th scope="col">Product</th>
                        <th scope="col">Category</th>
                        <th scope="col">Stock</th>
                        <th scope="col">Reorder</th>
                      </tr>
                    </thead>
                    <tbody>
                      {data.low_stock_products.map((item) => (
                        <tr key={item.id}>
                          <td className="table-primary-text">
                            <Link to={`/products/${item.id}/edit`}>
                              {item.name}
                            </Link>
                          </td>
                          <td>{item.category_name}</td>
                          <td>
                            <span className="status-pill status-pill-warn">
                              {item.quantity_on_hand}
                            </span>
                          </td>
                          <td>{item.reorder_level}</td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              )}
            </article>
          </section>
        </>
      ) : null}
    </section>
  )
}
