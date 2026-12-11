import { apiRequest } from './api.js'

export function requireBusinessId(businessId) {
  if (businessId === null || businessId === undefined || businessId === '') {
    throw new Error('Select a business before loading or saving records.')
  }
  return businessId
}

export function requireCsrfToken(csrfToken) {
  if (!csrfToken) {
    throw new Error(
      'A CSRF token is unavailable. Refresh your session and try again.',
    )
  }
  return csrfToken
}

export function buildQueryString(params = {}) {
  const searchParams = new URLSearchParams()

  for (const [key, value] of Object.entries(params)) {
    if (value !== undefined && value !== null && value !== '') {
      searchParams.set(key, String(value))
    }
  }

  const serialized = searchParams.toString()
  return serialized ? `?${serialized}` : ''
}

export function createBusinessResourceClient(resourceName) {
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

    update(businessId, recordId, payload, csrfToken) {
      const id = requireBusinessId(businessId)
      return apiRequest(`businesses/${id}/${resourceName}/${recordId}/`, {
        body: payload,
        csrfToken: requireCsrfToken(csrfToken),
        method: 'PATCH',
      })
    },

    archive(businessId, recordId, csrfToken) {
      const id = requireBusinessId(businessId)
      return apiRequest(`businesses/${id}/${resourceName}/${recordId}/`, {
        csrfToken: requireCsrfToken(csrfToken),
        method: 'DELETE',
      })
    },
  }
}

export async function listAllActiveRecords(
  resourceClient,
  businessId,
  requestOptions = {},
) {
  const records = []
  let page = 1

  while (true) {
    const data = await resourceClient.list(
      businessId,
      { is_archived: 'false', page, page_size: 100 },
      requestOptions,
    )
    records.push(...(data.results || []))
    if (!data.next) {
      break
    }
    page += 1
  }

  return records
}
