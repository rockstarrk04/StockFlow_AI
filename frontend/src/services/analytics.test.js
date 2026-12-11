import assert from 'node:assert/strict'
import test from 'node:test'
import {
  downloadInventoryReportCsv,
  downloadSalesReportCsv,
  getDashboardAnalytics,
  getDemandForecast,
  getInventoryReport,
  getSalesReport,
} from './analytics.js'

test('analytics service helpers require an active businessId', () => {
  for (const fn of [
    () => getDashboardAnalytics(null),
    () => getInventoryReport(undefined),
    () => downloadInventoryReportCsv(''),
    () => getSalesReport(null),
    () => downloadSalesReportCsv(undefined),
    () => getDemandForecast(null),
  ]) {
    assert.throws(fn, /Select a business before loading or saving records\./)
  }
})
