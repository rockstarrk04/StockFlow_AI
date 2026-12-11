import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { useAuth } from '../app/useAuth.js'
import StatusBanner from '../components/StatusBanner.jsx'
import {
  downloadInventoryReportCsv,
  downloadSalesReportCsv,
  getInventoryReport,
  getSalesReport,
} from '../services/analytics.js'
import { getApiErrorMessage } from '../services/api.js'

const emptyReportState = {
  data: null,
  error: '',
  key: null,
}

function formatDateTime(isoString) {
  if (!isoString) {
    return '—'
  }
  const date = new Date(isoString)
  return Number.isNaN(date.getTime()) ? isoString : date.toLocaleString()
}

export default function ReportsPage() {
  const { activeBusinessId, activeMembership } = useAuth()
  const isAdmin = activeMembership?.role === 'admin'

  const [activeTab, setActiveTab] = useState('inventory')
  const [lowStockOnly, setLowStockOnly] = useState(false)
  const [startInput, setStartInput] = useState('')
  const [endInput, setEndInput] = useState('')
  const [appliedRange, setAppliedRange] = useState({ start: '', end: '' })
  const [rangeError, setRangeError] = useState('')

  const [inventoryState, setInventoryState] = useState(emptyReportState)
  const [salesState, setSalesState] = useState(emptyReportState)
  const [isExporting, setIsExporting] = useState(false)
  const [exportFeedback, setExportFeedback] = useState(null)

  const inventoryKey =
    activeBusinessId && isAdmin && activeTab === 'inventory'
      ? `${activeBusinessId}|inv|${lowStockOnly}`
      : null
  const salesKey =
    activeBusinessId && isAdmin && activeTab === 'sales'
      ? `${activeBusinessId}|sales|${appliedRange.start}|${appliedRange.end}`
      : null

  const isLoadingInventory =
    Boolean(inventoryKey) && inventoryState.key !== inventoryKey
  const isLoadingSales = Boolean(salesKey) && salesState.key !== salesKey

  useEffect(() => {
    if (!inventoryKey) {
      return undefined
    }

    const controller = new AbortController()

    getInventoryReport(
      activeBusinessId,
      { low_stock_only: lowStockOnly ? 'true' : 'false' },
      { signal: controller.signal },
    )
      .then((data) => {
        setInventoryState({ data, error: '', key: inventoryKey })
      })
      .catch((error) => {
        if (error?.name === 'AbortError') {
          return
        }
        setInventoryState({
          data: null,
          error: getApiErrorMessage(error, 'Unable to load inventory report.'),
          key: inventoryKey,
        })
      })

    return () => controller.abort()
  }, [activeBusinessId, inventoryKey, lowStockOnly])

  useEffect(() => {
    if (!salesKey) {
      return undefined
    }

    const controller = new AbortController()

    getSalesReport(
      activeBusinessId,
      {
        end_date: appliedRange.end,
        start_date: appliedRange.start,
      },
      { signal: controller.signal },
    )
      .then((data) => {
        setSalesState({ data, error: '', key: salesKey })
      })
      .catch((error) => {
        if (error?.name === 'AbortError') {
          return
        }
        setSalesState({
          data: null,
          error: getApiErrorMessage(error, 'Unable to load sales report.'),
          key: salesKey,
        })
      })

    return () => controller.abort()
  }, [activeBusinessId, appliedRange.end, appliedRange.start, salesKey])

  function handleApplySalesDates(event) {
    event.preventDefault()
    if (startInput && endInput && startInput > endInput) {
      setRangeError('End date must be on or after start date.')
      return
    }
    setRangeError('')
    setAppliedRange({ start: startInput, end: endInput })
  }

  function handleClearSalesDates() {
    setRangeError('')
    setStartInput('')
    setEndInput('')
    setAppliedRange({ start: '', end: '' })
  }

  async function handleExportCsv() {
    setIsExporting(true)
    setExportFeedback(null)

    try {
      if (activeTab === 'inventory') {
        await downloadInventoryReportCsv(activeBusinessId, {
          low_stock_only: lowStockOnly ? 'true' : 'false',
        })
      } else {
        await downloadSalesReportCsv(activeBusinessId, {
          end_date: appliedRange.end,
          start_date: appliedRange.start,
        })
      }
      setExportFeedback({
        variant: 'success',
        message: 'CSV report downloaded.',
      })
    } catch (error) {
      setExportFeedback({
        variant: 'error',
        message: getApiErrorMessage(error, 'Unable to export CSV report.'),
      })
    } finally {
      setIsExporting(false)
    }
  }

  if (!activeBusinessId) {
    return (
      <section className="dashboard-page">
        <section className="dashboard-empty-state" role="status">
          <h2>No business selected</h2>
          <p>Select a business before viewing reports.</p>
        </section>
      </section>
    )
  }

  if (!isAdmin) {
    return (
      <section className="dashboard-page" aria-labelledby="reports-page-title">
        <header className="dashboard-page-heading">
          <p className="dashboard-eyebrow">ANALYTICS</p>
          <h1 id="reports-page-title">Reports</h1>
        </header>
        <section className="dashboard-empty-state" role="status">
          <h2>Admin access required</h2>
          <p>
            Inventory and sales reports and CSV exports are restricted to
            business Admins.
          </p>
          <Link className="secondary-button button-link" to="/dashboard">
            Return to workspace
          </Link>
        </section>
      </section>
    )
  }

  const inventoryReport = inventoryKey ? inventoryState.data : null
  const salesReport = salesKey ? salesState.data : null

  return (
    <section className="dashboard-page" aria-labelledby="reports-page-title">
      <header className="dashboard-page-heading page-heading-row">
        <div>
          <p className="dashboard-eyebrow">ANALYTICS</p>
          <h1 id="reports-page-title">Reports & CSV Export</h1>
          <p>
            Review detailed inventory valuation and sales summaries, or export
            either report as CSV.
          </p>
        </div>
        <button
          className="primary-button"
          disabled={isExporting}
          onClick={handleExportCsv}
          type="button"
        >
          {isExporting
            ? 'Exporting...'
            : activeTab === 'inventory'
              ? 'Export inventory CSV'
              : 'Export sales CSV'}
        </button>
      </header>

      <StatusBanner
        message={exportFeedback?.message}
        onDismiss={() => setExportFeedback(null)}
        variant={exportFeedback?.variant}
      />

      <div className="tab-bar" role="tablist" aria-label="Report type">
        <button
          aria-selected={activeTab === 'inventory'}
          className={
            activeTab === 'inventory'
              ? 'tab-button tab-button-active'
              : 'tab-button'
          }
          onClick={() => {
            setActiveTab('inventory')
            setExportFeedback(null)
          }}
          role="tab"
          type="button"
        >
          Inventory report
        </button>
        <button
          aria-selected={activeTab === 'sales'}
          className={
            activeTab === 'sales' ? 'tab-button tab-button-active' : 'tab-button'
          }
          onClick={() => {
            setActiveTab('sales')
            setExportFeedback(null)
          }}
          role="tab"
          type="button"
        >
          Sales report
        </button>
      </div>

      {activeTab === 'inventory' ? (
        <section className="panel-card">
          <div className="toolbar">
            <label className="checkbox-filter">
              <input
                checked={lowStockOnly}
                onChange={(event) => setLowStockOnly(event.target.checked)}
                type="checkbox"
              />
              <span>Show low-stock items only</span>
            </label>
          </div>

          <StatusBanner message={inventoryState.error} variant="error" />

          {isLoadingInventory ? (
            <p className="loading-state" role="status">
              Loading inventory report...
            </p>
          ) : inventoryReport ? (
            <>
              <dl className="detail-summary-grid report-summary-grid">
                <div>
                  <dt>Products shown</dt>
                  <dd>{inventoryReport.total_products}</dd>
                </div>
                <div>
                  <dt>Low-stock items</dt>
                  <dd>{inventoryReport.low_stock_count}</dd>
                </div>
                <div>
                  <dt>Stock value (cost)</dt>
                  <dd>{inventoryReport.total_stock_value}</dd>
                </div>
                <div>
                  <dt>Retail value</dt>
                  <dd>{inventoryReport.total_retail_value}</dd>
                </div>
              </dl>

              {inventoryReport.rows.length === 0 ? (
                <p className="table-empty-state">
                  No matching active products found.
                </p>
              ) : (
                <div className="table-scroll">
                  <table className="data-table">
                    <thead>
                      <tr>
                        <th scope="col">Product</th>
                        <th scope="col">SKU</th>
                        <th scope="col">Category</th>
                        <th scope="col">Stock</th>
                        <th scope="col">Reorder</th>
                        <th scope="col">Cost</th>
                        <th scope="col">Selling</th>
                        <th scope="col">Stock value</th>
                        <th scope="col">Status</th>
                      </tr>
                    </thead>
                    <tbody>
                      {inventoryReport.rows.map((row) => (
                        <tr key={row.id}>
                          <td className="table-primary-text">{row.name}</td>
                          <td className="mono-cell">{row.sku}</td>
                          <td>{row.category_name}</td>
                          <td>{row.quantity_on_hand}</td>
                          <td>{row.reorder_level}</td>
                          <td>{row.cost_price}</td>
                          <td>{row.selling_price}</td>
                          <td>{row.stock_value}</td>
                          <td>
                            <span
                              className={
                                row.is_low_stock
                                  ? 'status-pill status-pill-warn'
                                  : 'status-pill status-pill-active'
                              }
                            >
                              {row.is_low_stock ? 'Low stock' : 'Healthy'}
                            </span>
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              )}
            </>
          ) : null}
        </section>
      ) : (
        <section className="panel-card">
          <form className="toolbar toolbar-wrap" onSubmit={handleApplySalesDates}>
            <div className="toolbar-filters">
              <label className="toolbar-filter" htmlFor="sales-report-start">
                <span>From</span>
                <input
                  id="sales-report-start"
                  onChange={(event) => setStartInput(event.target.value)}
                  type="date"
                  value={startInput}
                />
              </label>
              <label className="toolbar-filter" htmlFor="sales-report-end">
                <span>To</span>
                <input
                  id="sales-report-end"
                  onChange={(event) => setEndInput(event.target.value)}
                  type="date"
                  value={endInput}
                />
              </label>
              <button className="primary-button button-sm" type="submit">
                Apply
              </button>
              {(startInput || endInput || appliedRange.start || appliedRange.end) && (
                <button
                  className="secondary-button button-sm"
                  onClick={handleClearSalesDates}
                  type="button"
                >
                  All time
                </button>
              )}
            </div>
          </form>

          <StatusBanner message={rangeError} variant="error" />
          <StatusBanner message={salesState.error} variant="error" />

          {isLoadingSales ? (
            <p className="loading-state" role="status">
              Loading sales report...
            </p>
          ) : salesReport ? (
            <>
              <dl className="detail-summary-grid report-summary-grid">
                <div>
                  <dt>Total sales</dt>
                  <dd>{salesReport.total_sales_count}</dd>
                </div>
                <div>
                  <dt>Total units sold</dt>
                  <dd>{salesReport.total_units_sold}</dd>
                </div>
                <div>
                  <dt>Total revenue</dt>
                  <dd>{salesReport.total_revenue}</dd>
                </div>
                <div>
                  <dt>Period</dt>
                  <dd>
                    {salesReport.start_date || salesReport.end_date
                      ? `${salesReport.start_date || 'Start'} to ${salesReport.end_date || 'Today'}`
                      : 'All time'}
                  </dd>
                </div>
              </dl>

              <h2 className="panel-title">Product sales breakdown</h2>
              {salesReport.product_breakdown.length === 0 ? (
                <p className="table-empty-state">
                  No sales recorded for the selected period.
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
                      {salesReport.product_breakdown.map((row) => (
                        <tr key={row.product_id}>
                          <td className="table-primary-text">{row.name}</td>
                          <td className="mono-cell">{row.sku}</td>
                          <td>{row.units_sold}</td>
                          <td>{row.revenue}</td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              )}

              <h2 className="panel-title report-section-heading">Sales orders</h2>
              {salesReport.sales.length === 0 ? (
                <p className="table-empty-state">
                  No sales orders in this period.
                </p>
              ) : (
                <div className="table-scroll">
                  <table className="data-table">
                    <thead>
                      <tr>
                        <th scope="col">Sale</th>
                        <th scope="col">Date</th>
                        <th scope="col">Customer</th>
                        <th scope="col">Items</th>
                        <th scope="col">Total</th>
                        <th scope="col">Details</th>
                      </tr>
                    </thead>
                    <tbody>
                      {salesReport.sales.map((sale) => (
                        <tr key={sale.id}>
                          <td className="mono-cell">#{sale.id}</td>
                          <td>{formatDateTime(sale.created_at)}</td>
                          <td>{sale.customer_name}</td>
                          <td>{sale.item_count}</td>
                          <td>{sale.total_amount}</td>
                          <td>
                            <Link
                              className="secondary-button button-sm button-link"
                              to={`/sales/${sale.id}`}
                            >
                              View
                            </Link>
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              )}
            </>
          ) : null}
        </section>
      )}
    </section>
  )
}
