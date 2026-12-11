import { apiRequest, downloadApiFile } from './api.js'
import { buildQueryString, requireBusinessId } from './businessResources.js'

export function getDashboardAnalytics(businessId, params = {}, requestOptions = {}) {
  const id = requireBusinessId(businessId)
  const query = buildQueryString(params)
  return apiRequest(`businesses/${id}/analytics/dashboard/${query}`, requestOptions)
}

export function getInventoryReport(businessId, params = {}, requestOptions = {}) {
  const id = requireBusinessId(businessId)
  const query = buildQueryString(params)
  return apiRequest(
    `businesses/${id}/analytics/inventory-report/${query}`,
    requestOptions,
  )
}

export function downloadInventoryReportCsv(businessId, params = {}) {
  const id = requireBusinessId(businessId)
  const query = buildQueryString(params)
  return downloadApiFile(
    `businesses/${id}/analytics/inventory-report/export/${query}`,
    `business-${id}-inventory-report.csv`,
  )
}

export function getSalesReport(businessId, params = {}, requestOptions = {}) {
  const id = requireBusinessId(businessId)
  const query = buildQueryString(params)
  return apiRequest(
    `businesses/${id}/analytics/sales-report/${query}`,
    requestOptions,
  )
}

export function downloadSalesReportCsv(businessId, params = {}) {
  const id = requireBusinessId(businessId)
  const query = buildQueryString(params)
  return downloadApiFile(
    `businesses/${id}/analytics/sales-report/export/${query}`,
    `business-${id}-sales-report.csv`,
  )
}

export function getDemandForecast(businessId, params = {}, requestOptions = {}) {
  const id = requireBusinessId(businessId)
  const query = buildQueryString(params)
  return apiRequest(
    `businesses/${id}/analytics/forecast/${query}`,
    requestOptions,
  )
}
