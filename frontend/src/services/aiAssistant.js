import { apiRequest } from './api.js'
import { requireBusinessId, requireCsrfToken } from './businessResources.js'

export function askBusinessAssistant(businessId, payload, csrfToken) {
  const id = requireBusinessId(businessId)
  return apiRequest(`businesses/${id}/ai-assistant/chat/`, {
    body: payload,
    csrfToken: requireCsrfToken(csrfToken),
    method: 'POST',
  })
}
