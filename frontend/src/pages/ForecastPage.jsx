import { useEffect, useMemo, useState } from 'react'
import { Link } from 'react-router-dom'
import {
  Bar,
  BarChart,
  CartesianGrid,
  Legend,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts'
import { useAuth } from '../app/useAuth.js'
import StatusBanner from '../components/StatusBanner.jsx'
import { getDemandForecast } from '../services/analytics.js'
import { getApiErrorMessage } from '../services/api.js'

const emptyForecastState = {
  data: null,
  error: '',
  key: null,
}

const riskBadgeClass = {
  high: 'status-pill status-pill-danger',
  low: 'status-pill status-pill-active',
  medium: 'status-pill status-pill-warn',
}

const riskLabel = {
  high: 'High risk',
  low: 'Low risk',
  medium: 'Medium risk',
}

export default function ForecastPage() {
  const { activeBusinessId, activeMembership } = useAuth()
  const isAdmin = activeMembership?.role === 'admin'

  const [lookbackDays, setLookbackDays] = useState('30')
  const [forecastDays, setForecastDays] = useState('14')
  const [riskFilter, setRiskFilter] = useState('all')
  const [forecastState, setForecastState] = useState(emptyForecastState)

  const requestKey =
    activeBusinessId && isAdmin
      ? `${activeBusinessId}|${lookbackDays}|${forecastDays}`
      : null
  const isLoading = Boolean(requestKey) && forecastState.key !== requestKey
  const data = requestKey ? forecastState.data : null
  const loadError = requestKey ? forecastState.error : ''

  useEffect(() => {
    if (!requestKey) {
      return undefined
    }

    const controller = new AbortController()

    getDemandForecast(
      activeBusinessId,
      {
        forecast_days: forecastDays,
        lookback_days: lookbackDays,
      },
      { signal: controller.signal },
    )
      .then((response) => {
        setForecastState({
          data: response,
          error: '',
          key: requestKey,
        })
      })
      .catch((error) => {
        if (error?.name === 'AbortError') {
          return
        }
        setForecastState({
          data: null,
          error: getApiErrorMessage(
            error,
            'Unable to load demand forecast. Please try again.',
          ),
          key: requestKey,
        })
      })

    return () => controller.abort()
  }, [activeBusinessId, forecastDays, lookbackDays, requestKey])

  const filteredItems = useMemo(() => {
    const items = data?.items || []
    if (riskFilter === 'high') {
      return items.filter((item) => item.stockout_risk === 'high')
    }
    if (riskFilter === 'at_risk') {
      return items.filter(
        (item) => item.stockout_risk === 'high' || item.stockout_risk === 'medium',
      )
    }
    return items
  }, [data, riskFilter])

  const chartData = useMemo(
    () =>
      (data?.items || []).slice(0, 8).map((item) => ({
        current_stock: Number(item.current_stock),
        estimated_demand: Number(item.estimated_demand),
        name: item.sku,
      })),
    [data],
  )

  if (!activeBusinessId) {
    return (
      <section className="dashboard-page">
        <section className="dashboard-empty-state" role="status">
          <h2>No business selected</h2>
          <p>Select a business before viewing demand forecasts.</p>
        </section>
      </section>
    )
  }

  if (!isAdmin) {
    return (
      <section className="dashboard-page" aria-labelledby="forecast-page-title">
        <header className="dashboard-page-heading">
          <p className="dashboard-eyebrow">AI FORECASTING</p>
          <h1 id="forecast-page-title">Demand forecast</h1>
        </header>
        <section className="dashboard-empty-state" role="status">
          <h2>Admin access required</h2>
          <p>
            Demand forecasting and reorder recommendations are restricted to
            business Admins.
          </p>
          <Link className="secondary-button button-link" to="/dashboard">
            Return to workspace
          </Link>
        </section>
      </section>
    )
  }

  return (
    <section className="dashboard-page" aria-labelledby="forecast-page-title">
      <header className="dashboard-page-heading page-heading-row">
        <div>
          <p className="dashboard-eyebrow">AI FORECASTING</p>
          <h1 id="forecast-page-title">Demand Forecast & Stock Alerts</h1>
          <p>
            Moving-average demand estimates and advisory reorder quantities for{' '}
            <strong>{activeMembership?.business_name}</strong>.
          </p>
        </div>
        <div className="table-actions">
          <Link
            className="secondary-button button-link"
            state={{
              initialMode: 'forecast_explain',
              initialPrompt:
                'Explain our moving-average demand forecast, stockout risks, and recommended reorder quantities.',
            }}
            to="/assistant"
          >
            Explain with AI
          </Link>
          <Link className="secondary-button button-link" to="/purchases/new">
            Record purchase
          </Link>
        </div>
      </header>

      <StatusBanner
        message="Advisory only: moving-average forecasts estimate demand from past sales and never modify inventory stock automatically."
        variant="info"
      />

      <section className="panel-card">
        <div className="toolbar toolbar-wrap">
          <div className="toolbar-filters">
            <label className="toolbar-filter" htmlFor="forecast-lookback">
              <span>History window</span>
              <select
                id="forecast-lookback"
                onChange={(event) => setLookbackDays(event.target.value)}
                value={lookbackDays}
              >
                <option value="7">Last 7 days</option>
                <option value="14">Last 14 days</option>
                <option value="30">Last 30 days</option>
                <option value="60">Last 60 days</option>
                <option value="90">Last 90 days</option>
              </select>
            </label>

            <label className="toolbar-filter" htmlFor="forecast-horizon">
              <span>Forecast horizon</span>
              <select
                id="forecast-horizon"
                onChange={(event) => setForecastDays(event.target.value)}
                value={forecastDays}
              >
                <option value="7">Next 7 days</option>
                <option value="14">Next 14 days</option>
                <option value="30">Next 30 days</option>
              </select>
            </label>

            <label className="toolbar-filter" htmlFor="forecast-risk-filter">
              <span>Show</span>
              <select
                id="forecast-risk-filter"
                onChange={(event) => setRiskFilter(event.target.value)}
                value={riskFilter}
              >
                <option value="all">All active products</option>
                <option value="at_risk">At risk (High + Medium)</option>
                <option value="high">High risk only</option>
              </select>
            </label>
          </div>
          {data && (
            <p className="pagination-summary">
              Window: {data.window_start} to {data.window_end}
            </p>
          )}
        </div>
      </section>

      <StatusBanner message={loadError} variant="error" />

      {isLoading ? (
        <section className="panel-card">
          <p className="loading-state" role="status">
            Calculating demand forecast...
          </p>
        </section>
      ) : data ? (
        <>
          <section className="kpi-grid" aria-label="Forecast summary">
            <article className="kpi-card">
              <p className="kpi-label">Products analyzed</p>
              <p className="kpi-value">{data.total_products}</p>
              <p className="kpi-meta">{data.lookback_days}-day moving average</p>
            </article>
            <article
              className={
                data.high_risk_count > 0 ? 'kpi-card kpi-card-warn' : 'kpi-card'
              }
            >
              <p className="kpi-label">High stockout risk</p>
              <p className="kpi-value">{data.high_risk_count}</p>
              <p className="kpi-meta">
                Demand exceeds stock in {data.forecast_days} days
              </p>
            </article>
            <article className="kpi-card">
              <p className="kpi-label">At-risk items</p>
              <p className="kpi-value">{data.at_risk_count}</p>
              <p className="kpi-meta">High or medium stockout risk</p>
            </article>
            <article className="kpi-card">
              <p className="kpi-label">Items to reorder</p>
              <p className="kpi-value">{data.products_needing_reorder}</p>
              <p className="kpi-meta">
                Total units: {data.total_recommended_reorder_qty}
              </p>
            </article>
          </section>

          <section className="panel-card chart-panel">
            <h2 className="panel-title">
              Current stock vs. {data.forecast_days}-day estimated demand
            </h2>
            {chartData.length === 0 ? (
              <p className="table-empty-state">No active products to forecast.</p>
            ) : (
              <div className="chart-container">
                <ResponsiveContainer width="100%" height={260}>
                  <BarChart data={chartData}>
                    <CartesianGrid strokeDasharray="3 3" stroke="#e6ebf2" />
                    <XAxis dataKey="name" tick={{ fontSize: 12 }} />
                    <YAxis tick={{ fontSize: 12 }} />
                    <Tooltip />
                    <Legend />
                    <Bar
                      dataKey="current_stock"
                      fill="#0f766e"
                      name="Current stock"
                    />
                    <Bar
                      dataKey="estimated_demand"
                      fill="#2458a6"
                      name="Estimated demand"
                    />
                  </BarChart>
                </ResponsiveContainer>
              </div>
            )}
          </section>

          <section className="panel-card">
            <h2 className="panel-title">Stockout risk & reorder recommendations</h2>
            {filteredItems.length === 0 ? (
              <div className="table-empty-state" role="status">
                <h3>No matching products</h3>
                <p>
                  {data.total_products === 0
                    ? 'Add active products to begin forecasting.'
                    : 'No products match the selected risk filter.'}
                </p>
              </div>
            ) : (
              <div className="table-scroll">
                <table className="data-table">
                  <thead>
                    <tr>
                      <th scope="col">Product</th>
                      <th scope="col">SKU</th>
                      <th scope="col">Sold ({data.lookback_days}d)</th>
                      <th scope="col">Avg / day</th>
                      <th scope="col">Est. demand ({data.forecast_days}d)</th>
                      <th scope="col">Stock</th>
                      <th scope="col">Reorder lvl</th>
                      <th scope="col">Days left</th>
                      <th scope="col">Risk</th>
                      <th scope="col">Recommended reorder</th>
                    </tr>
                  </thead>
                  <tbody>
                    {filteredItems.map((item) => (
                      <tr key={item.product_id}>
                        <td className="table-primary-text">{item.name}</td>
                        <td className="mono-cell">{item.sku}</td>
                        <td>{item.sold_in_window}</td>
                        <td>{item.avg_daily_demand}</td>
                        <td>{item.estimated_demand}</td>
                        <td>{item.current_stock}</td>
                        <td>{item.reorder_level}</td>
                        <td>
                          {item.days_of_stock_left !== null
                            ? `${item.days_of_stock_left}d`
                            : '—'}
                        </td>
                        <td>
                          <span className={riskBadgeClass[item.stockout_risk]}>
                            {riskLabel[item.stockout_risk]}
                          </span>
                        </td>
                        <td>
                          <strong>{item.recommended_reorder_qty}</strong>
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
          </section>
        </>
      ) : null}
    </section>
  )
}
