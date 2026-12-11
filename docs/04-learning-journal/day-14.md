# Day 14 — AI Business Assistant & Sprint 2 Review

## 1. Today's Objective

Integrate a backend-only LLM provider (Google Gemini API), build grounded prompt construction from authorized business analytics and forecasts, expose a rate-limited read-only chat API (`FR-23`), build the React AI Assistant interface, and review Sprint 2 readiness.

## 2. Concepts to Learn

- **LLM API integration:** Calling Google Gemini's `generateContent` HTTPS API from Django (`urllib.request`) using `GEMINI_API_KEY` stored only in backend environment configuration.
- **Prompt engineering & context construction:** Supplying verified JSON summaries (`analytics.services` and `analytics.forecasting`) inside a strict system instruction so the model summarizes real numbers instead of guessing.
- **AI hallucinations:** Recognizing that generative models can invent facts when context is missing, so critical math (`total_sales_revenue`, `estimated_demand`, `recommended_reorder_qty`) must always be computed by deterministic Python/PostgreSQL code before the prompt is built.
- **API keys and secrets:** Keeping `GEMINI_API_KEY` strictly in `backend/.env` (passed in the `x-goog-api-key` header, never in React code, URLs, or error responses).
- **Data privacy & role scoping (`NFR-06`):** Enforcing `IsBusinessMember` for the route, scoping all queries to the URL's `business_id`, rejecting Staff `sales_summary` requests with `403`, and omitting Admin-only financial totals from Staff prompts.
- **Rate limiting:** Using DRF `ScopedRateThrottle` (`ai_assistant`, configurable via `AI_ASSISTANT_RATE_LIMIT`, default `20/hour`) to protect API quota and return `429 Too Many Requests` when exceeded.
- **Read-only AI design:** Ensuring the assistant has no write tools and never alters `Product.quantity_on_hand` or `StockMovement`.

## 3. Traditional Calculations vs. Generative AI, Stock Safety, and Data Protection

### Traditional Calculations vs. Generative AI

- **Traditional calculations** (Days 12–13) are deterministic SQL/Decimal computations: given the same `SaleItem` and `Product` rows, `Sum(quantity * unit_price)` and `calculate_product_forecast(...)` always produce the exact same audited number.
- **Generative AI** (Day 14) excels at natural-language explanation—turning structured tables, low-stock alerts, and forecast outputs into clear, readable summaries and next-step checklists for busy operators. It complements deterministic calculations rather than replacing them.

### Why AI Should Not Directly Modify Stock

1. **Unpredictable interpretation:** Natural language is ambiguous; misreading "we sold 10 packs" vs. "10 units" could corrupt inventory balances.
2. **Auditability and concurrency guarantees:** Purchases and sales require `transaction.atomic()`, `select_for_update()` row locks, historical cost/price snapshots, and `StockMovement` ledger entries. Bypassing those workflows violates `NFR-07`–`NFR-10`.
3. **Human approval:** An operator must review advisory reorder suggestions before placing an actual purchase order.

### How Business Data Is Protected

1. **Tenant isolation:** `IsBusinessMember` verifies the signed-in user belongs to the URL's `business_id`, and every query filters by `business_id`.
2. **Role-aware context trimming:** Admins receive sales revenue, valuation, low-stock, and forecast context; Staff receive only operational low-stock and forecast quantities (`sales_summary` returns `403`, and revenue/cost fields are omitted).
3. **Backend-only secrets & minimal payloads:** `GEMINI_API_KEY` stays on the server, and only compact top-N summaries are sent—never passwords, customer PII lists, or raw database tables.

## 4. Work Completed

- **Configuration:** Added `GEMINI_API_KEY`, `GEMINI_MODEL`, `AI_ASSISTANT_TIMEOUT_SECONDS`, and `DEFAULT_THROTTLE_RATES['ai_assistant']` in [`backend/backend/settings.py`](../../../backend/backend/settings.py) and placeholders in [`backend/.env.example`](../../../backend/.env.example).
- **Backend (`ai_assistant`):** Implemented [`services.py`](../../../backend/ai_assistant/services.py), [`serializers.py`](../../../backend/ai_assistant/serializers.py), [`views.py`](../../../backend/ai_assistant/views.py), and [`urls.py`](../../../backend/ai_assistant/urls.py) (`POST /api/businesses/<business_id>/ai-assistant/chat/`), mounted in [`backend/backend/urls.py`](../../../backend/backend/urls.py). Added 7 mocked & security tests in [`backend/ai_assistant/tests.py`](../../../backend/ai_assistant/tests.py).
- **Frontend:** Added [`aiAssistant.js`](../../../frontend/src/services/aiAssistant.js) (+ [`aiAssistant.test.js`](../../../frontend/src/services/aiAssistant.test.js)), built [`AssistantPage.jsx`](../../../frontend/src/pages/AssistantPage.jsx) (`/assistant`) with quick prompts (Admin sales summary, low-stock explanation, forecast explanation), chat history, context chips, and error/rate-limit handling, and linked **Explain with AI** from [`ForecastPage.jsx`](../../../frontend/src/pages/ForecastPage.jsx).

## 5. Sprint 2 Review

The React application now covers the primary day-to-day StockFlow AI workflows end-to-end against Django REST Framework and PostgreSQL:
- Session authentication, CSRF protection, registration, and multi-business switching.
- Catalog and contact management (Products, Categories, Suppliers, Customers) with search, filtering, pagination, and Admin-only archiving.
- Multi-item Purchase and Sale recording, listing, and detail inspection with atomic stock updates and concurrency-safe oversell prevention.
- Admin dashboard KPIs, Recharts charts, inventory/sales reports, CSV exports, moving-average demand forecasting, and read-only AI Business Assistant explanations.

Remaining core MVP items outside Sprint 2 (`FR-19` stock-movement history UI/API, `FR-24`–`FR-25` Admin member/settings management) and deployment milestones (Docker, CI/CD) remain clearly documented for future work.

## 6. Verification

- Backend full test suite (`manage.py test --verbosity 2` against PostgreSQL): **117 tests passed** (including 7 mocked/security tests in `ai_assistant.tests` and PostgreSQL `ConcurrentSaleTests`).
- Django checks (`manage.py check --database default` and `manage.py makemigrations --check --dry-run`): passed with no issues and no pending migrations.
- OpenAPI schema validation (`manage.py spectacular --validate`): passed with 0 errors/warnings across 23 API paths.
- Frontend production build (`npm.cmd run build`), ESLint (`npm.cmd run lint`), and Node unit tests (`npm.cmd test`): passed (13 unit tests covering navigation, AI assistant/analytics/order/business-resource services, and product/order validation).
- Live calls to Google Gemini API and interactive browser clicking against running dev servers were not executed in this session (automated tests mocked `urllib.request.urlopen`, and no local accounts or live API keys were created).
