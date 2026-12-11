import {
  createBusinessResourceClient,
  listAllActiveRecords,
} from './businessResources.js'

export const categoriesApi = createBusinessResourceClient('categories')
export const productsApi = createBusinessResourceClient('products')

export function listAllActiveCategories(businessId, requestOptions = {}) {
  return listAllActiveRecords(categoriesApi, businessId, requestOptions)
}

export function listAllActiveProducts(businessId, requestOptions = {}) {
  return listAllActiveRecords(productsApi, businessId, requestOptions)
}
