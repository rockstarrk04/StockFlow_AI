import {
  createBusinessResourceClient,
  listAllActiveRecords,
} from './businessResources.js'

export const suppliersApi = createBusinessResourceClient('suppliers')
export const customersApi = createBusinessResourceClient('customers')

export function listAllActiveSuppliers(businessId, requestOptions = {}) {
  return listAllActiveRecords(suppliersApi, businessId, requestOptions)
}

export function listAllActiveCustomers(businessId, requestOptions = {}) {
  return listAllActiveRecords(customersApi, businessId, requestOptions)
}
