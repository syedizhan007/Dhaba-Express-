# Dhaba Express Online — Implementation Tasks

**Version:** 1.0
**Status:** Core implementation, final UI, and GitHub publication verified
**References:** specs.md, plan.md, AGENTS.md

Complete sequentially unless dependencies allow safe independent work. Mark a task [x] only after its required evidence passes. Keep failed or blocked tasks unchecked and record the blocker. IDs are stable for progress reports and commits. M0 is a preparation gate, not an additional course milestone.

## M0 — Starter and contract discovery

- [x] M0.01 Obtain the original FastAPI starter repository/ZIP and its 67 ready-made tests; if absent, request them before claiming course parity.
- [x] M0.02 Inspect pyproject.toml, lockfile, existing modules, seed data, starter README and original test assertions. Record Python/library compatibility.
- [x] M0.03 Map course file paths to plan.md; confirm exact public DTOs, env names, menu seed, item_count, status codes, timing header and SSE contracts.
- [x] M0.04 Preserve original starter files/tests; document disagreements between starter, PDF and specs before implementation.
- [x] M0.05 Set up environment using uv and run initial test collection. Record missing/failing tests as baseline, not as passed.

## M1 — Config, database and startup

**Depends on:** M0. **Verify:** uv run pytest tests/test_1_setup.py

- [x] M1.01 Configure compatible dependencies in pyproject/lockfile; retain course tooling.
- [x] M1.02 Add .env.example placeholders and .gitignore rules for secrets, local DB, caches and build artifacts.
- [x] M1.03 Implement typed settings, required secrets/staff credentials and numeric defaults/bounds.
- [x] M1.04 Inspect/reuse starter SQLModel tables; implement engine and request-scoped SessionDep with yield cleanup, foreign key enforcement and correct SQLite connection configuration.
- [x] M1.05 Create idempotent database initialization with supplied seed menu; bootstrap hashed staff credentials without duplicate accounts or resetting existing passwords.
- [x] M1.06 Wire lifespan startup/shutdown; prepare app factory/dependency overrides where the starter permits.
- [x] M1.07 Register centralized domain-error handler; do not leak exceptions/stack traces; retain standard validation responses.
- [x] M1.08 Implement request timing middleware and explicit CORS only if required by separate frontend origin.
- [x] M1.09 Implement GET /health and verify /docs works.
- [x] M1.10 Run original M1 suite; confirm app starts, seed idempotency, health and middleware; record result.

## M2 — Validation and public response schemas

**Depends on:** M1. **Verify:** uv run pytest tests/test_2_schemas.py

- [x] M2.01 Implement UserCreate with username normalization before pattern validation; enforce password constraints.
- [x] M2.02 Implement MenuFilter with price bound, optional spicy/search, and unknown-filter rejection.
- [x] M2.03 Implement OrderItemIn with positive dish ID and quantity 1–20 (default 1).
- [x] M2.04 Implement OrderCreate with 1–10 items, no duplicate IDs, trimmed address, optional bounded note.
- [x] M2.05 Ensure spoofed role, user ID, status, price and total are never used; match starter's ignore/reject behavior.
- [x] M2.06 Implement order-list pagination/status validation and positive path ID rules.
- [x] M2.07 Define explicit UserPublic, DishPublic, OrderItemPublic and OrderPublic models; calculate required public fields per starter.
- [x] M2.08 Define Token, CookStarted and SalesReport schemas; verify all private fields are excluded.
- [x] M2.09 Run original M2 and M1 tests; record actual results.

## M3 — Menu API

**Depends on:** M2. **Verify:** uv run pytest tests/test_3_menu.py

- [x] M3.01 Register menu APIRouter in main app.
- [x] M3.02 Implement GET /menu with available-only filter, alphabetical ordering, optional price/spicy/case-insensitive search filters and combined filters.
- [x] M3.03 Implement GET /menu/{dish_id}, positive ID validation, missing/unavailable 404 and safe public response model.
- [x] M3.04 Verify no cost price or availability flag in public results.
- [x] M3.05 Run original M3 suite and prior suites; record results.

## M4 — Accounts, JWT and permissions

**Depends on:** M2, M3. **Verify:** uv run pytest tests/test_4_auth.py

- [x] M4.01 Implement password hashing and verification with pwdlib Argon2; prepare a valid dummy hash.
- [x] M4.02 Implement authenticate with normalized username, generic error behavior and dummy verification for absent user.
- [x] M4.03 Implement JWT creation and verification using configured secret, allowed algorithm, subject and expiration; reject missing/tampered/expired tokens.
- [x] M4.04 Implement OAuth2 token dependency, get_current_user using trusted database identity and require_staff.
- [x] M4.05 Implement POST /auth/register (201), always customer role; handle database uniqueness race as 409.
- [x] M4.06 Implement POST /auth/token with OAuth2 form (200) and consistent 401 failure with WWW-Authenticate: Bearer.
- [x] M4.07 Implement GET /auth/me with public model and no hash.
- [x] M4.08 Add tests if absent for spoofed role, invalid tokens and staff-only permissions without modifying original tests.
- [x] M4.09 Run original M4 and prior suites; record results.

## M5 — Order management and ownership

**Depends on:** M4. **Verify:** uv run pytest tests/test_5_orders.py

- [x] M5.01 Implement shared get_owned_order dependency: missing or foreign order returns 404; staff access supported.
- [x] M5.02 Implement POST /orders for eligible customer; fetch all requested dishes in one query and reject missing/unavailable dishes with 400.
- [x] M5.03 Compute total from trusted database prices, persist snapshot names/unit prices, items and order in one transaction; new status placed; return 201.
- [x] M5.04 Implement GET /orders for caller's own orders, ordered newest first with stable ID tie-break, status/limit/offset.
- [x] M5.05 Implement GET /orders/{order_id} using ownership dependency and response model.
- [x] M5.06 Implement POST /orders/{order_id}/cancel: ownership check and atomic placed-only state update; 409 for other states.
- [x] M5.07 Test spoofed prices, duplicate items, missing dishes, cross-user reads/cancels and persistence/transaction rollback. Original tests cover the first cases; the separate rollback test verifies no partial rows remain.
- [x] M5.08 Run original M5 and prior suites; record results.

## M6 — Payment, weather and kitchen orchestration

**Depends on:** M5. **Verify:** uv run pytest tests/test_6_kitchen.py

- [x] M6.01 Create and close a shared async HTTP client with lifespan; provide testable dependency; implement weather request with 5s timeout, rain=>50, dry/error=>30 delivery minutes.
- [x] M6.02 Reuse simulated payment provider; implement up to three attempts, 2s timeout per attempt, typed PaymentFailed when exhausted; replace provider in tests.
- [x] M6.03 Implement atomic claim_waiting_orders: single database operation placed->paying, commit before dispatch; return IDs/totals.
- [x] M6.04 Create application-wide two-stove asyncio semaphore shared across batches; use one worker for baseline process-local coordination.
- [x] M6.05 Implement process_order: catch expected payment failure per order, persist failed; on success persist paid, acquire stove, persist cooking, simulate cook time, persist delivered + ETA, release in finally.
- [x] M6.06 Implement process_all using TaskGroup, isolate expected per-order failures and ensure session/thread safety; do not block event loop with synchronous DB/network calls.
- [x] M6.07 Implement staff-only POST /kitchen/cook: return immediate 202 {waiting: count}, use BackgroundTasks after atomic claim; no dispatch when zero.
- [x] M6.08 Add race test for concurrent claiming and cancellation; prove a placed order is claimed or cancelled, never both.
- [x] M6.09 Test overlapping kitchen batches, max two cooking at once, transient/permanent failures, timeout and weather fallback without real network/payments.
- [x] M6.10 Run original M6 and prior suites; record results.

## M7 — SSE, sales report and web interface

**Depends on:** M6. **Verify:** uv run pytest (all original 67 tests when provided)

- [x] M7.01 Implement fresh-session current status reader or reuse starter helper; preserve status event ordering required by original tests.
- [x] M7.02 Implement GET /orders/{order_id}/events with owner/staff authorization before streaming; send initial/current status and committed changes.
- [x] M7.03 Close SSE on delivered/failed/cancelled and client disconnect; clean up resources and support reconnect.
- [x] M7.04 Implement GET /reports/sales staff-only: all orders, sparse status counts per original tests, delivered-only revenue and best seller (null for no delivered items).
- [x] M7.05 Serve provided static frontend or connect approved separate frontend after API routes; do not shadow API paths.
- [x] M7.06 Connect register/login forms and current user; keep short-lived bearer tokens in memory; show validation and authentication errors.
- [x] M7.07 Connect available menu filters, cart quantities, address/note checkout and backend-confirmed totals.
- [x] M7.08 Connect My Orders, status filters and placed-only cancel; implement bearer-authenticated SSE tracking with loading/reconnect/terminal states, never token-in-URL.
- [x] M7.09 Connect staff kitchen action and sales report; hide staff controls for customers and enforce permissions on API.
- [x] M7.10 Verify desktop/tablet/mobile layout, form labels, empty/loading/error states, contrast and keyboard navigation.
- [x] M7.11 Test cross-user SSE, terminal stream closure, empty report and delivered-only revenue/best seller.
- [x] M7.12 Run original full pytest suite; record actual count, failures/skips and exit code. Do not report 67/67 unless verified.
- [x] M7.13 Verify the browser journey with a customer and staff: register -> login -> order -> cooking -> SSE delivered -> sales report. Separate original and added tests verify cancel, failure, and cross-user denial.

## Optional bonus tasks — only once M1–M7 pass

### B1 — Staff menu management
- [x] B1.01 Add staff-only GET/POST `/staff/menu` and PATCH `/staff/menu/{dish_id}` with separate staff schemas.
- [x] B1.02 Enforce case-insensitive duplicate-name conflict, validation and partial updates; unavailable dishes remain hidden publicly.
- [x] B1.03 Connect staff menu editor and verify authorization/CRUD with separate tests.

### B2 — Dish photo uploads (after B1)
- [x] B2.01 Validate JPEG/PNG/WebP content/type, 1 MB size and 2000-pixel dimensions; generate UUID identifiers and ignore client filenames. SQL storage has no upload path.
- [x] B2.02 Persist re-encoded photos in SQL and connect the staff uploader/public preview with safe image headers.
- [x] B2.03 Test valid image, wrong type/content, oversize, unauthorized access and traversal filename.

### B3 — Account lockout
- [x] B3.01 Persist five failed password attempts followed by a one-minute lock, generic error response and expiry/reset behavior.
- [x] B3.02 Per-account attempts are limited through the database lockout; unknown names use a dummy hash and the same generic response. IP-wide limiting remains deferred.
- [x] B3.03 Test threshold, expiry, reset and generic failure behavior.

### B4 — Order-room chat compatible with serverless hosting
- [x] B4.01 Define authenticated GET/POST order-room messages; authorize owner/staff before reads or writes.
- [x] B4.02 Validate messages and isolate rooms in SQL; no persistent socket or in-memory room state.
- [x] B4.03 Connect UI with short polling and test unauthorized/cross-room access. WebSocket transport is deferred.

### B5 — MCP read-only tools
- [x] B5.01 Verify MCP Python SDK 2.4.1 mounted on FastAPI with stateless JSON Streamable HTTP; document public tools.
- [x] B5.02 Expose read-only available menu and price tools, with no cost price, users, orders or secrets.
- [x] B5.03 Test tool listing, filtering and privacy independently of REST middleware.

## Optional production track

### D1 — Docker
- [x] D1.01 Dockerfile and .dockerignore added with non-root single-worker runtime and health check; GitHub Actions container build passed on commit `23e6e66`.
- [ ] D1.02 Smoke-test startup, /health and mounted persistent database. Keep single worker while stove coordination is process-local.

### D2 — PostgreSQL/Supabase
- [ ] D2.01 Introduce migration path and managed PostgreSQL configuration without breaking SQLite/test baseline.
- [ ] D2.02 Verify transactions, concurrency and equivalent schema/query behavior; choose persistent storage for dish uploads.
- [ ] D2.03 Document hosting and backup configuration; run integration tests only against authorized test database.

### D3 — Refresh tokens and CI
- [ ] D3.01 Define short-lived access plus rotated/revocable refresh tokens with secure HttpOnly cookie, origin/CSRF protections and hashed refresh storage.
- [ ] D3.02 Implement refresh/logout, rate limiting and rotation/replay tests.
- [x] D3.03 GitHub Actions test/syntax/container workflow, secret scan, and scoped dependency audit passed on commit `23e6e66` (run 52270681837). Pillow's ImageMath advisory has no fix and the application does not import that module.

## Final submission checklist

- [x] S.01 Update README with requirements, env placeholders, uv startup/test commands, architecture, limits and demo captures.
- [x] S.02 Run full course suite unchanged; record actual count and separate added-test results.
- [x] S.03 Confirm no real secrets/tokens/database dumps in staged files; review role/ownership protections and public response fields. Staged-file scan and authorization tests passed; only .env.example placeholders were detected.
- [x] S.04 Verify final UI end-to-end and capture screenshots of one completed order.
- [x] S.05 Prepare repository link: https://github.com/syedizhan007/Dhaba-Express-. The public main branch contains the application, original tests, documentation, environment example, and five demo screenshots; repository description and all 12 requested topics are visible on GitHub.
- [ ] S.07 Explain modules, data flow, security, async behavior and trade-offs without relying on AI during assessment (developer presentation remains to be completed).
- [x] S.06 Record remaining limitations and optional features not implemented.

## Progress record

| Milestone | Status | Verification evidence |
|---|---|---|
| M0 | Verified | 2026-12-28: `uv run pytest --collect-only -q -p no:cacheprovider`, exit 0, 67 cases collected |
| M1 | Verified | 2026-12-28: milestone suite plus prior suites, exit 0, 7 passed |
| M2 | Verified | 2026-12-28: milestone suite plus prior suites, exit 0, 24 passed |
| M3 | Verified | 2026-12-28: milestone suite plus prior suites, exit 0, 31 passed |
| M4 | Verified | 2026-12-28: milestone suite plus prior suites, exit 0, 41 passed |
| M5 | Verified | 2026-12-28: milestone suite plus prior suites, exit 0, 50 passed |
| M6 | Verified | 2026-12-28: milestone suite plus prior suites, exit 0, 61 passed |
| M7 | Verified | 2026-12-28 final rerun: original seven test files, exit 0, 67 passed/0 failed/0 skipped; full `uv run pytest -q -p no:cacheprovider`, exit 0, 73 passed/0 failed/0 skipped (6 added). Original test files byte-match the course ZIP. `node --check app/static/app.js`, exit 0; `uv run python -m compileall -q app`, exit 0. Browser: desktop 1280px, tablet 768px, mobile 390px; no horizontal overflow. Form labels present, keyboard focus visible, errors announced, spicy badge contrast 5.24:1. Customer order Rs 430 delivered by SSE; staff report showed Rs 430 revenue. Screenshots saved in `submission/screenshots/`. |
| Optional extensions | Local and CI verified; hosted staff workflow pending | 2026-12-28: `uv sync --frozen --group dev`, exit 0; `uv run pytest -q -p no:cacheprovider`, exit 0, 87 passed/0 failed/0 skipped (67 unchanged original + 20 separate tests); original two-stove test passed 12 consecutive focused runs; `node --check app/static/app.js` and `uv run python -m compileall -q app`, exit 0. GitHub Actions run 52270681837 passed 87 tests, secret scan, syntax, audit, and Docker build. Vercel deployment for `23e6e66` is Ready. Live synthetic customer registration, login, menu filtering, order placement, chat, SSE initial event, authorization denials, and own-order cancellation passed. Live MCP tool listing and calls passed. Local staff menu, chat, and kitchen start passed; new hosted staff/photo flows need staff sign-in to verify. |

When recording progress, include date, command, exit code, total passed/failed/skipped, and relevant unresolved blockers. Check off only the tasks whose evidence is available.
