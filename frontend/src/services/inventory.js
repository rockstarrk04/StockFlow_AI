import { createBusinessResourceClient } from './businessResources.js'

export const categoriesApi = createBusinessResourceClient('categories')
export const productsApi = createBusinessResourceClient('products')

export async function listAllActiveCategories(businessId, requestOptions = {}) {
  const categories = []
  let page = 1

  while (true) {
    const data = await categoriesApi.list(
      businessId,
      { is_archived: 'false', page, page_size: 100 },
      requestOptions,
    )
    categories.push(...(data.results || []))
    if (!data.next) {
      break
    }
    page += 1
  }

  return categories
}
