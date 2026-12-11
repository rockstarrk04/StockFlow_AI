import assert from 'node:assert/strict'
import test from 'node:test'
import { askBusinessAssistant } from './aiAssistant.js'

test('askBusinessAssistant requires businessId and csrfToken', () => {
  assert.throws(
    () => askBusinessAssistant(null, { question: 'Hello' }, 'token'),
    /Select a business before loading or saving records\./,
  )
  assert.throws(
    () => askBusinessAssistant(1, { question: 'Hello' }, ''),
    /CSRF token is unavailable/,
  )
})
