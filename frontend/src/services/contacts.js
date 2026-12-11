import { createBusinessResourceClient } from './businessResources.js'

export const suppliersApi = createBusinessResourceClient('suppliers')
export const customersApi = createBusinessResourceClient('customers')
