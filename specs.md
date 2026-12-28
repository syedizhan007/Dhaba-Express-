# Dhaba Express Online — Product & Technical Specification

**Version:** 1.0
**Status:** Verified against the supplied starter and tests
**Source:** FastAPI From First Route to Dhaba Express Online, slides 56–72, with relevant validation and security requirements from earlier slides.

## 1. Product overview

Dhaba Express Online is a Pakistani restaurant ordering application. Customers browse available dishes, create accounts, place orders, cancel eligible orders, and see real-time order updates. Restaurant staff start kitchen processing, monitor order progress, and view sales reports. The project demonstrates a complete FastAPI backend, not merely a frontend simulation.

### Objectives
- Build a working, secure REST API and connect it to a usable web interface.
- Persist users, dishes, orders and order items across application restarts.
- Demonstrate Pydantic schemas, dependency injection, SQLModel, JWT authentication, async processing, SSE and automated tests.
- Complete the seven course milestones and pass the 67 original course tests.

### Scope
**Required:** registration, login, menu browsing and filters, cart/checkout, personal orders, cancellation, staff kitchen processing, simulated payment retries, weather-based delivery estimates, real-time order status, staff sales reporting and automated tests.

**Optional after core completion:** staff menu management, dish photos, account lockout, WebSocket chat, read-only MCP tools, Docker, PostgreSQL/Supabase, refresh tokens and enhanced deployment.

**Out of scope:** real payment collection, live rider GPS, multiple restaurants, third-party delivery integration and AI-generated recommendations.

## 2. Technology requirements

| Layer | Technology |
|---|---|
| Backend | Python, FastAPI, Uvicorn |
| Request and response validation | Pydantic v2; pydantic-settings |
| Database | SQLite and SQLModel |
| Authentication | pwdlib with Argon2; PyJWT; OAuth2 bearer access tokens |
| Background processing | FastAPI BackgroundTasks, asyncio TaskGroup and shared semaphore |
| External HTTP | Shared async HTTP client compatible with the course starter |
| Live updates | Server-Sent Events (SSE) |
| Testing | pytest, FastAPI TestClient and mocked external services |
| Frontend | Course-provided HTML/CSS/JavaScript; React + TypeScript + Tailwind may optionally replace it without changing the backend API |
| Package management | uv |
| Currency | PKR, stored as integer rupees |

Use dependencies and versions supported by the original course starter and tests. Do not replace FastAPI with Express or Python tests with JavaScript tests. Version-specific APIs must be verified before use.

## 3. User roles and permissions

| Capability | Visitor | Customer | Staff |
|---|---|---|---|
| View/filter public menu | Yes | Yes | Yes |
| Register a customer account | Yes | — | — |
| Login | Yes | Yes | Yes |
| View current user | No | Own | Own |
| Place order | No | Yes | No (staff may use a separate customer account) |
| List own orders | No | Yes | Yes |
| View/stream a specific order | No | Own only | Any |
| Cancel a placed order | No | Own only | Any |
| Start kitchen processing | No | No | Yes |
| View sales report | No | No | Yes |

Public registration always creates a customer account. A staff account is bootstrapped using server-side configuration; clients must never assign themselves a staff role.

## 4. Functional requirements

### M1 — Configuration, database and application startup
- Validate settings at startup; fail safely if mandatory values are missing or invalid.
- Configure database engine and a request-scoped session dependency with guaranteed cleanup.
- Initialize tables, seed the supplied menu only when the dishes table is empty, and ensure the staff account exists without duplicating it or overwriting a changed password.
- Register centralized error handling and request timing middleware.
- Expose a public health endpoint and automatically generated API documentation at /docs.
- Reuse shared external HTTP clients during application lifespan and close them at shutdown.

### M2 — Validation and public schemas

| Schema | Rules |
|---|---|
| UserCreate | Username trim/lowercase before validation; 3–20 lowercase letters, digits or underscores; password 8–64 characters |
| MenuFilter | Optional max_price >= 1, spicy boolean, search <= 30 characters; reject unknown filter keys |
| OrderItemIn | dish_id positive integer; quantity 1–20, default 1 |
| OrderCreate | 1–10 distinct items; trimmed address 10–200 characters; optional note <= 200 characters; duplicate dish IDs rejected |
| OrderListQuery | Optional valid status; limit 1–50 (default 20); offset >= 0 (default 0) |

Path IDs must be positive integers. Accept supported Pydantic boolean coercions for query filters. Invalid input produces HTTP 422. Never trust client-supplied ownership, price, total, role or status. Ignore unrecognized order fields such as a spoofed price, unless the original starter schema explicitly requires rejecting them; in either case, calculate the price on the server. Public response models must whitelist fields and exclude secrets.

### M3 — Menu
- Show only available dishes, sorted alphabetically by name.
- Support maximum-price, spicy and case-insensitive name filters, including combinations.
- Return one available dish by ID; return 404 for missing/unavailable dishes.
- Public menu responses expose name, selling price and spicy flag, not cost price or availability flag.

### M4 — Accounts and security
- Register customers with unique normalized usernames and hashed passwords.
- Login accepts the OAuth2 form username/password and returns a signed, expiring access token.
- Invalid credentials return identical 401 messages whether the user exists or not; verify a dummy hash when the user is unknown.
- Authenticate bearer tokens by verifying signature, allowed algorithm, expiration and associated active user.
- Resolve identity and role from trusted server data. Missing/invalid/expired tokens return 401; insufficient role returns 403.
- Return the current user via /auth/me without password or hash.

### M5 — Orders
- Allow customers to submit validated dish IDs, quantities, delivery address and optional note.
- Load all requested dishes in one database query. Missing or unavailable dishes return 400.
- Calculate totals using database prices, snapshot dish name and unit price, and persist the order and items in one transaction.
- New orders have status placed; return the created order.
- List only the caller's own orders, newest first, with status, limit and offset filters.
- Customers may retrieve, cancel and stream only their own orders; unauthorized ownership access returns 404 (not 403).
- Staff may access any individual order. Cancel only while placed; reject all other states with 409.
- Cancellation and kitchen claiming must be atomic so a concurrent request cannot overwrite a claimed order.

### M6 — Payment, kitchen and delivery estimates
- A staff request to start cooking atomically claims every placed order by changing its status to paying in one database operation; return 202 with the claimed count immediately, including zero if none exist.
- Process claimed orders asynchronously. Repeated staff requests must not double-claim an order.
- Use the supplied simulated payment company; no real money or card details.
- Each payment attempt has a 2-second timeout; at most 3 total attempts. Exhausted retries mark only that order failed; sibling orders continue.
- After payment success, store paid. A shared application-wide semaphore permits a maximum of 2 orders in cooking state concurrently, including overlapping batches.
- Acquire a stove, store cooking, simulate cooking, store delivered, and release the stove even on errors.
- Fetch the weather estimate through a shared HTTP client: rain > 0 means 50 minutes, otherwise 30 minutes. Missing data, timeout, network or parsing failure falls back to 30 minutes. Default HTTP timeout: 5 seconds.
- Persist each status change. Handle failures without leaving a stove permanently occupied. The course's delivered status represents completion of simulated kitchen processing with the delivery estimate, not verified real-world delivery.
- Background execution is an educational in-process workflow; durable recovery after server failure and real-payment idempotency are production enhancements.

### M7 — Live status, web experience and reports
- SSE endpoint authenticates and authorizes before streaming. Read current status from a fresh database session, send initial state plus subsequent changes, and close after delivered, failed or cancelled.
- Do not hold one database transaction open throughout the stream. Clean up promptly when clients disconnect; support reconnecting to current state.
- For authenticated browser streaming, use a bearer-authenticated fetch stream or another secure supported mechanism; do not place bearer tokens in URLs.
- Staff-only sales report counts all orders. The starter's by_status contract includes only statuses present; revenue and best seller use delivered orders only.
- Revenue is the sum of delivered order totals; best seller is the dish with the highest delivered quantity, or null when no delivered items exist.

## 5. Order lifecycle

```text
placed -> paying -> paid -> cooking -> delivered
   |         |
   |         +-> failed
   +-> cancelled
```

| Transition | Initiator | Condition |
|---|---|---|
| New -> placed | Customer | Valid cart, available dishes, server-computed total |
| placed -> cancelled | Owner or staff | Atomic check that current status is placed |
| placed -> paying | Staff kitchen action | Atomic claim |
| paying -> paid | Payment service | Payment succeeds |
| paying -> failed | Payment service | All attempts exhausted |
| paid -> cooking | Kitchen worker | Stove slot acquired |
| cooking -> delivered | Kitchen worker | Simulated cooking finishes; ETA saved |

Terminal states: delivered, failed, cancelled. No arbitrary state-edit endpoint is permitted.

## 6. Data model

Use the original SQLModel starter definitions where supplied. The following describes required logical fields, not an instruction to rename existing starter classes or columns.

| Entity | Fields |
|---|---|
| User | id (PK), username (unique), password_hash, role |
| Dish | id (PK), name (unique), price, spicy, available |
| Order | id (PK), user_id (FK), status, address, note (nullable), total, delivery_minutes (nullable), created_at |
| OrderItem | id (PK), order_id (FK), dish_id (FK), dish_name, unit_price, quantity, line_total |

Enforce foreign keys, positive selling prices, valid quantities, unique usernames and allowed statuses. Preserve order item snapshots when a menu price changes. Use UTC timestamps and appropriate indexes for username lookup, order ownership and status. Use the course's supplied initial menu; do not substitute a guessed seed dataset.

### Public response models
- UserPublic: id, username, role.
- DishPublic: id, name, price, spicy.
- OrderItemPublic: dish_id, dish_name, unit_price, quantity, stored line_total (unit_price × quantity).
- OrderPublic: id, status, address, note, total, delivery_minutes, items, created_at, item_count. item_count sums quantities.
- Token: access_token, token_type (bearer).
- CookStarted: waiting (number of newly claimed orders).
- SalesReport: orders, by_status, revenue, best_seller.

Return explicit Pydantic response models; do not serialize unrestricted database objects.

## 7. Core API contract

All routes use the course's root-level paths. JSON is the default request/response format except OAuth2 login form data and SSE responses.

| Method & endpoint | Access | Success | Main errors |
|---|---|---:|---|
| GET /health | Public | 200 | 503 if database unavailable |
| GET /menu | Public | 200 | 422 |
| GET /menu/{dish_id} | Public | 200 | 404, 422 |
| POST /auth/register | Public | 201 | 409, 422 |
| POST /auth/token | Public | 200 | 401, 422 |
| GET /auth/me | Authenticated | 200 | 401 |
| POST /orders | Customer | 201 | 400, 401, 403, 422 |
| GET /orders | Authenticated | 200 | 401, 422 |
| GET /orders/{order_id} | Owner/staff | 200 | 401, 404, 422 |
| POST /orders/{order_id}/cancel | Owner/staff | 200 | 401, 404, 409, 422 |
| POST /kitchen/cook | Staff | 202 | 401, 403 |
| GET /orders/{order_id}/events | Owner/staff | 200 (SSE) | 401, 404, 422 |
| GET /reports/sales | Staff | 200 | 401, 403 |

### Order request example
```json
{
  "items": [{"dish_id": 1, "quantity": 2}],
  "address": "House 12, Gulshan, Karachi",
  "note": "Less spicy"
}
```

### Sales report example
```json
{
  "orders": 3,
  "by_status": {
    "placed": 1, "delivered": 1, "failed": 1
  },
  "revenue": 700,
  "best_seller": "Biryani"
}
```
Illustrative values only; actual results derive from the database.

Domain errors return JSON {"detail": "message"}; preserve FastAPI's standard structured 422 validation errors unless the starter specifies another shape. Include WWW-Authenticate: Bearer for authentication failures. Never expose stack traces. Add the request timing header consistently; preserve the starter's header name and timing units.

## 8. Frontend requirements

### Customer experience
- Registration and login with clear form errors.
- Responsive public menu with price, spicy and search filters.
- Cart with quantity controls, remove action, order preview, address and optional note.
- Checkout uses backend-confirmed totals; display placement confirmation and validation errors.
- My Orders with newest-first orders, status filters, cancellation when placed, live status and delivery ETA.
- Show loading, empty, offline/reconnecting, payment-failed and cancelled states.

### Staff experience
- Role-restricted dashboard and Start cooking action with immediate claimed-count feedback.
- Sales report showing total orders, counts by status, delivered revenue in PKR and best seller.
- Staff order detail/live monitoring for orders accessible under existing API contracts. A bulk kitchen board may be an optional staff-only extension, not an undocumented change to GET /orders.

Use a clear mobile-responsive restaurant interface. No fake ordering, kitchen status or reports stored only in frontend state. Hide unauthorized UI controls, while always enforcing permissions on the server.

## 9. Security and non-functional requirements

- Use Argon2 hashes; never store or log plaintext passwords, bearer tokens or secret keys.
- Keep secrets and staff credentials in server-side environment settings. Commit only .env.example; exclude real .env files.
- Restrict cross-origin requests to configured trusted origins when frontend and API are separate.
- Use parameterized ORM queries, input constraints, safe text rendering and public response models.
- Keep bearer access tokens in client memory by default; use HTTPS in production.
- Preserve ownership isolation across reads, cancels and SSE; ensure unauthorized staff actions are denied.
- Use atomic database operations for claim/cancel and transaction-safe order creation.
- External calls must have bounded timeout and retries. Test suites must not need network or money.
- Keep database/session dependencies and business services modular and testable.
- Core configuration includes database URL, secret key, token lifetime, staff credentials, stove count (default 2), weather configuration and payment limits. Use the starter's original variable names.
- SQLite is the required baseline; managed PostgreSQL/Supabase is an optional later migration, not a replacement for the original test environment.

## 10. Optional extensions

Complete and test M1–M7 before bonus work. One independently tested bonus is sufficient for the PDF's bonus rubric.

| ID | Feature | Acceptance requirement |
|---|---|---|
| B1 | Staff menu management | Staff adds/updates dishes; duplicate conflict; only submitted fields update; customers denied |
| B2 | Dish images | Staff image upload with type/content and size checks, generated safe filenames, no path traversal |
| B3 | Account lockout | Rate-limit authentication attempts; five failed passwords trigger a one-minute account lock; generic error behavior avoids account enumeration |
| B4 | WebSocket order chat | Authenticated owner/staff room only; validate message length; no cross-order leakage |
| B5 | MCP menu tools | Public read-only available-menu/price data; no private orders, users or cost data; use a compatible MCP implementation |
| D1 | Docker | Reproducible build and health check |
| D2 | PostgreSQL/Supabase | Migrations, equivalent persistence tests; object storage if uploads are used in stateless deployments |
| D3 | Refresh tokens | Secure cookies, rotation/revocation, origin/CSRF protection, logout, rate limits and CI |

## 11. Acceptance criteria and verification

Use the original seven Python test files from the course. The PDF specifies 67 tests total; exact per-suite counts are not supplied in the PDF and must not be invented.

| Milestone | Original suite | Required verification |
|---|---|---|
| M1 | tests/test_1_setup.py | App boots, config/seed/session/health/middleware correct |
| M2 | tests/test_2_schemas.py | Valid schemas, duplicate dish rejection, address normalization, unknown query rejection |
| M3 | tests/test_3_menu.py | Available-only menu, alphabetical order, filters, hidden private fields |
| M4 | tests/test_4_auth.py | Registration/login, hash verification, JWT, staff restriction |
| M5 | tests/test_5_orders.py | Server prices, order ownership, pagination, atomic cancellation |
| M6 | tests/test_6_kitchen.py | Immediate 202, no double claim, three attempts, weather fallback, maximum 2 cooking orders |
| M7 | Full suite / original reporting and SSE tests | Authorized stream, terminal close, delivered-only revenue and best seller |

Use temporary databases, mocked weather and a controllable simulated payment service. Run the original tests unchanged where available. Add independent tests for newly specified race-condition and security requirements; do not modify existing tests to force a pass.

### Definition of done
- All original 67 tests pass with `uv run pytest`.
- An end-to-end demonstration works: register -> log in -> order -> staff starts kitchen -> live status -> delivered -> sales report.
- A separate user cannot access another customer's order or stream.
- No plaintext password, actual secret, or internal price is exposed publicly.
- README explains configuration, local startup, test commands and architecture.
- Submit repository link and screenshots or short video of the complete order journey.

### Course grading
| Category | Marks |
|---|---:|
| Working application | 35 |
| API design | 15 |
| Security | 20 |
| Async and kitchen | 15 |
| Ability to explain the implementation | 15 |
| Total core | 100 |
| Optional bonus | +10 |

## 12. Assumptions and contract precedence

The original starter and its seven unchanged test files are present and define exact names, seed data, environment variables, response shapes, timing header, and unspecified status-code details. They collect 67 cases. The implementation uses a process-local ordered status journal and a shared semaphore per application event loop; run one server worker. Separate test results and current progress are recorded in tasks.md.
