import { apiRequest } from './api.js'
import {
  buildQueryString,
  requireBusinessId,
  requireCsrfToken,
} from './businessResources.js'

function createOrderResourceClient(resourceName) {
  return {
    list(businessId, params = {}, requestOptions = {}) {
      const id = requireBusinessId(businessId)
      const query = buildQueryString(params)
      return apiRequest(`businesses/${id}/${resourceName}/${query}`, requestOptions)
    },

    retrieve(businessId, recordId, requestOptions = {}) {
      const id = requireBusinessId(businessId)
      return apiRequest(
        `businesses/${id}/${resourceName}/${recordId}/`,
        requestOptions,
      )
    },

    create(businessId, payload, csrfToken) {
      const id = requireBusinessId(businessId)
      return apiRequest(`businesses/${id}/${resourceName}/`, {
        body: payload,
        csrfToken: requireCsrfToken(csrfToken),
        method: 'POST',
      })
    },
  }
}

export const purchasesApi = createOrderResourceClient('purchases')
export const salesApi = createOrderResourceClient('sales')
