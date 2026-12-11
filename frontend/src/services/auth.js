import { apiRequest } from './api.js'

export async function loginWithPassword(credentials) {
  const csrfResponse = await apiRequest('accounts/login/')
  if (typeof csrfResponse?.csrf_token !== 'string') {
    throw new Error('The server did not provide a CSRF token.')
  }

  return apiRequest('accounts/login/', {
    body: credentials,
    csrfToken: csrfResponse.csrf_token,
    method: 'POST',
  })
}

export function registerOwner(registration) {
  return apiRequest('accounts/register/', {
    body: registration,
    method: 'POST',
  })
}
