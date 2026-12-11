const API_BASE_URL = (import.meta.env?.VITE_API_BASE_URL || '/api').replace(
  /\/+$/,
  '',
)

export class ApiError extends Error {
  constructor(response, data) {
    const detail =
      typeof data === 'object' && data !== null ? data.detail : undefined
    const message =
      typeof detail === 'string'
        ? detail
        : `API request failed (${response.status} ${response.statusText})`

    super(message)
    this.name = 'ApiError'
    this.status = response.status
    this.data = data
  }
}

export function getApiFieldError(error, field) {
  if (!(error instanceof ApiError) || !error.data || typeof error.data !== 'object') {
    return ''
  }

  const fieldError = error.data[field]
  if (typeof fieldError === 'string') {
    return fieldError
  }
  if (Array.isArray(fieldError)) {
    return fieldError.filter((message) => typeof message === 'string').join(' ')
  }
  return ''
}

export function getApiErrorMessage(
  error,
  fallback = 'Something went wrong. Please try again.',
) {
  if (error instanceof ApiError) {
    const nonFieldError = getApiFieldError(error, 'non_field_errors')
    if (nonFieldError) {
      return nonFieldError
    }
    return error.message || fallback
  }
  if (error instanceof Error && error.message) {
    return error.message
  }
  return fallback
}

export async function apiRequest(path, options = {}) {
  const { body, csrfToken, headers: suppliedHeaders, ...requestOptions } =
    options
  const headers = new Headers(suppliedHeaders)
  const normalizedPath = path.replace(/^\/+/, '')

  if (body !== undefined && !headers.has('Content-Type')) {
    headers.set('Content-Type', 'application/json')
  }
  if (csrfToken) {
    headers.set('X-CSRFToken', csrfToken)
  }

  const response = await fetch(`${API_BASE_URL}/${normalizedPath}`, {
    ...requestOptions,
    body: body === undefined ? undefined : JSON.stringify(body),
    credentials: 'include',
    headers,
    method: requestOptions.method || (body === undefined ? 'GET' : 'POST'),
  })

  if (response.status === 204) {
    return null
  }

  const contentType = response.headers.get('content-type') || ''
  const data = contentType.includes('application/json')
    ? await response.json()
    : await response.text()

  if (!response.ok) {
    throw new ApiError(response, data)
  }

  return data
}

export async function downloadApiFile(path, fallbackFilename) {
  const normalizedPath = path.replace(/^\/+/, '')
  const response = await fetch(`${API_BASE_URL}/${normalizedPath}`, {
    credentials: 'include',
    method: 'GET',
  })

  if (!response.ok) {
    const contentType = response.headers.get('content-type') || ''
    const data = contentType.includes('application/json')
      ? await response.json()
      : await response.text()
    throw new ApiError(response, data)
  }

  const disposition = response.headers.get('content-disposition') || ''
  const filenameMatch = disposition.match(/filename="([^"]+)"/)
  const filename = filenameMatch?.[1] || fallbackFilename
  const blob = await response.blob()

  const objectUrl = URL.createObjectURL(blob)
  const link = document.createElement('a')
  link.href = objectUrl
  link.download = filename
  document.body.append(link)
  link.click()
  link.remove()
  URL.revokeObjectURL(objectUrl)
}
