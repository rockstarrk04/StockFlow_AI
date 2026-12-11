import { useEffect, useRef, useState } from 'react'
import { useLocation, useNavigate } from 'react-router-dom'
import { useAuth } from '../app/useAuth.js'
import FormField from '../components/FormField.jsx'
import StatusBanner from '../components/StatusBanner.jsx'
import { askBusinessAssistant } from '../services/aiAssistant.js'
import { getApiErrorMessage, getApiFieldError } from '../services/api.js'

const BASE_QUICK_PROMPTS = [
  {
    label: 'Explain low-stock items',
    mode: 'low_stock',
    question:
      'Which products are currently low on stock or below reorder level, and what should we prioritize?',
  },
  {
    label: 'Explain forecast recommendations',
    mode: 'forecast_explain',
    question:
      'Explain the moving-average demand forecast and recommended reorder quantities for our at-risk products.',
  },
]

const ADMIN_SALES_PROMPT = {
  label: 'Summarize recent sales',
  mode: 'sales_summary',
  question:
    'Summarize our sales revenue, total orders, and top-selling products.',
}

export default function AssistantPage() {
  const location = useLocation()
  const navigate = useNavigate()
  const { activeBusinessId, activeMembership, csrfToken } = useAuth()
  const isAdmin = activeMembership?.role === 'admin'
  const nextMessageId = useRef(1)

  const initialMode =
    location.state?.initialMode &&
    (isAdmin || location.state.initialMode !== 'sales_summary')
      ? location.state.initialMode
      : 'general'

  const [mode, setMode] = useState(initialMode)
  const [question, setQuestion] = useState(
    () => location.state?.initialPrompt || '',
  )
  const [questionError, setQuestionError] = useState('')
  const [requestError, setRequestError] = useState('')
  const [isSending, setIsSending] = useState(false)
  const [messages, setMessages] = useState([])

  useEffect(() => {
    if (location.state?.initialPrompt || location.state?.initialMode) {
      navigate(location.pathname, { replace: true, state: null })
    }
  }, [location.pathname, location.state, navigate])

  const quickPrompts = isAdmin
    ? [ADMIN_SALES_PROMPT, ...BASE_QUICK_PROMPTS]
    : BASE_QUICK_PROMPTS

  async function sendQuestion(targetQuestion, targetMode) {
    const trimmed = targetQuestion.trim()
    if (!trimmed) {
      setQuestionError('Enter a question for the assistant.')
      return
    }
    if (trimmed.length > 1000) {
      setQuestionError('Questions must be 1000 characters or fewer.')
      return
    }

    setIsSending(true)
    setQuestionError('')
    setRequestError('')

    const userMsgId = nextMessageId.current
    nextMessageId.current += 1
    setMessages((current) => [
      ...current,
      {
        id: userMsgId,
        mode: targetMode,
        role: 'user',
        text: trimmed,
      },
    ])

    try {
      const response = await askBusinessAssistant(
        activeBusinessId,
        {
          mode: targetMode,
          question: trimmed,
        },
        csrfToken,
      )
      const assistantMsgId = nextMessageId.current
      nextMessageId.current += 1
      setMessages((current) => [
        ...current,
        {
          contextSummary: response.context_summary,
          id: assistantMsgId,
          mode: response.mode,
          model: response.model,
          role: 'assistant',
          text: response.answer,
        },
      ])
      setQuestion('')
    } catch (error) {
      const fieldError = getApiFieldError(error, 'question')
      setQuestionError(fieldError)
      setRequestError(
        fieldError
          ? 'Please check your question.'
          : getApiErrorMessage(
              error,
              'Unable to get an AI response. Please try again.',
            ),
      )
    } finally {
      setIsSending(false)
    }
  }

  function handleSubmit(event) {
    event.preventDefault()
    sendQuestion(question, mode)
  }

  function handleQuickPrompt(preset) {
    setMode(preset.mode)
    setQuestion(preset.question)
    sendQuestion(preset.question, preset.mode)
  }

  if (!activeBusinessId) {
    return (
      <section className="dashboard-page">
        <section className="dashboard-empty-state" role="status">
          <h2>No business selected</h2>
          <p>Select a business before using the AI assistant.</p>
        </section>
      </section>
    )
  }

  return (
    <section className="dashboard-page" aria-labelledby="assistant-page-title">
      <header className="dashboard-page-heading">
        <p className="dashboard-eyebrow">AI ASSISTANT</p>
        <h1 id="assistant-page-title">AI Business Assistant</h1>
        <p>
          Ask questions about{' '}
          <strong>{activeMembership?.business_name}</strong> using verified
          backend inventory and forecast summaries.
        </p>
      </header>

      <StatusBanner
        message={
          isAdmin
            ? 'Read-only advisory assistant: answers use authorized business data for your selected business and cannot modify inventory or transactions.'
            : 'Read-only Staff mode: explains low-stock items and forecast quantities for your business without exposing Admin-only financial reports.'
        }
        variant="info"
      />

      <section className="panel-card" aria-label="Quick prompts">
        <h2 className="panel-title">Quick prompts</h2>
        <div className="quick-prompt-list">
          {quickPrompts.map((preset) => (
            <button
              className="secondary-button button-sm"
              disabled={isSending}
              key={preset.mode}
              onClick={() => handleQuickPrompt(preset)}
              type="button"
            >
              {preset.label}
            </button>
          ))}
        </div>
      </section>

      <section className="panel-card" aria-label="Assistant conversation">
        <div className="chat-thread" aria-live="polite">
          {messages.length === 0 ? (
            <div className="table-empty-state" role="status">
              <h3>Start a conversation</h3>
              <p>
                Choose a quick prompt above or type a question below to get
                grounded explanations from your business data.
              </p>
            </div>
          ) : (
            messages.map((message) => (
              <article
                className={
                  message.role === 'user'
                    ? 'chat-message chat-message-user'
                    : 'chat-message chat-message-assistant'
                }
                key={message.id}
              >
                <div className="chat-message-header">
                  <strong>
                    {message.role === 'user' ? 'You' : 'StockFlow AI'}
                  </strong>
                  {message.model && (
                    <span className="chat-message-meta">{message.model}</span>
                  )}
                </div>
                <p className="chat-message-body">{message.text}</p>
                {message.contextSummary && (
                  <div className="chat-context-chips">
                    <span className="status-pill status-pill-active">
                      Products: {message.contextSummary.total_products}
                    </span>
                    <span className="status-pill status-pill-warn">
                      Low stock: {message.contextSummary.low_stock_count}
                    </span>
                    <span className="status-pill status-pill-danger">
                      High risk: {message.contextSummary.high_risk_count}
                    </span>
                    {message.contextSummary.total_sales_revenue !== undefined && (
                      <span className="status-pill status-pill-active">
                        Revenue: {message.contextSummary.total_sales_revenue}
                      </span>
                    )}
                  </div>
                )}
              </article>
            ))
          )}
        </div>

        <StatusBanner
          message={requestError}
          onDismiss={() => setRequestError('')}
          variant="error"
        />

        <form className="form-stack chat-form" onSubmit={handleSubmit} noValidate>
          <FormField
            as="select"
            disabled={isSending}
            id="assistant-mode"
            label="Focus mode"
            name="mode"
            onChange={(event) => setMode(event.target.value)}
            value={mode}
          >
            <option value="general">General inventory & operations</option>
            {isAdmin && (
              <option value="sales_summary">Sales summary (Admin)</option>
            )}
            <option value="low_stock">Low-stock explanation</option>
            <option value="forecast_explain">Forecast recommendations</option>
          </FormField>

          <FormField
            as="textarea"
            disabled={isSending}
            error={questionError}
            hint="Maximum 1000 characters. Questions are answered from authorized backend data."
            id="assistant-question"
            label="Ask a question"
            maxLength={1000}
            name="question"
            onChange={(event) => {
              setQuestion(event.target.value)
              if (questionError) {
                setQuestionError('')
              }
            }}
            placeholder="e.g., Why should we reorder Coffee Beans and which items are at highest risk?"
            required
            rows={3}
            value={question}
          />

          <div className="form-actions">
            {messages.length > 0 && (
              <button
                className="secondary-button"
                disabled={isSending}
                onClick={() => setMessages([])}
                type="button"
              >
                Clear chat
              </button>
            )}
            <button
              className="primary-button"
              disabled={isSending}
              type="submit"
            >
              {isSending ? 'Thinking...' : 'Ask assistant'}
            </button>
          </div>
        </form>
      </section>
    </section>
  )
}
