# Dhaba Express Online — Implementation Plan

**Version:** 1.0
**Status:** Starter verified; implementation underway
**Companion documents:** specs.md, tasks.md, AGENTS.md

## 1. Objective and scope

Implement the FastAPI course capstone as a real, testable application. The plan follows the seven core milestones in specs.md, using the course-supplied starter and original Python tests rather than substituting another framework or inventing a competing test suite.

Deliver a working flow: register -> login -> browse menu -> place order -> staff starts cooking -> live status -> delivered -> sales report.

Core milestones M1–M7 are mandatory. Bonus B1–B5 and production D1–D3 are optional, and should not delay the core submission.

## 2. Architecture

```text
Browser (course HTML/CSS/JS; optional React client)
    | HTTP/JSON + Bearer JWT / authenticated SSE
    v
FastAPI + Uvicorn
    | request timing middleware / centralized errors
    | APIRouter + Pydantic validation
    | Depends: session, identity, staff, owned order
    v
Domain services
    |              |                  |
 SQLModel       Kitchen orchestration  Security
    |           |           |          |
 SQLite         Payment     Weather    Argon2 / JWT
                simulator   async HTTP
                + shared 2-stove semaphore
```

Keep routers focused on HTTP and response contracts; service modules contain domain decisions. The database is the source of truth. Frontend state is not authoritative for identities, prices, permission, payment, order status or reports.

### Platform choices

| Concern | Choice | Reason |
|---|---|---|
| Language/runtime | Python supported by starter | Course alignment |
| API | FastAPI and Uvicorn | Native dependency, route and OpenAPI support |
| Validation/configuration | Pydantic v2, pydantic-settings | Typed input, public response schemas, validated settings |
| Persistence | SQLModel, SQLite | Course baseline; transactions and relational data |
| Auth | pwdlib Argon2, PyJWT, OAuth2 bearer | Password verification and signed access tokens |
| Concurrency | BackgroundTasks, asyncio TaskGroup, shared semaphore | Course async learning objectives |
| Live updates | SSE supported by installed stack | One-way order status updates |
| Testing | pytest, TestClient, isolated DB, test doubles | Repeatable grading and regression |
| UI | Starter web interface first; optional React later | Complete core API without unnecessary frontend rewrite |
| Package manager | uv | Course workflow |

Do not choose exact package versions from examples alone. Inspect pyproject.toml, lockfile and original starter/test imports; verify compatibility with the course's version-specific APIs (lifespan, SSE, HTTP client, optional MCP). Use supported alternatives only when they preserve test contracts and document the decision.

## 3. Proposed file ownership

Preserve the starter's paths and module names wherever present. The following is the intended responsibility map, not a mandatory reorganization.

```text
dhaba-express/
  pyproject.toml
  uv.lock
  .env.example
  .gitignore
  README.md
  AGENTS.md
  specs.md
  plan.md
  tasks.md
  app/
    main.py             # create app, lifespan, middleware, router registration
    config.py           # typed environment settings
    database.py         # engine, session dependency, startup seeds
    models.py           # supplied SQLModel tables
    schemas.py          # Pydantic request/response models
    security.py         # hash, token, identity/role dependencies
    errors.py           # domain exceptions and handler contracts
    logs.py             # supplied logging helpers (if present)
    retry.py            # supplied retry helper (if present)
    payment_company.py  # supplied simulated payment provider
    services.py         # weather and payment integration
    kitchen.py          # atomic claims, orchestration, shared stove limit
    routers/
      menu.py
      auth.py
      orders.py
      kitchen.py
      reports.py
    static/             # supplied web interface
  tests/                # original course tests; separate added tests as needed
```

The supplied starter uses app/ and app/routers/, with seven original tests in tests/. Preserve ready-made models, errors, payment, retry, and static assets and keep the original tests unchanged. Exact starter contracts are: 64-character maximum password, stored line_total, quantity-based item_count, sparse by_status, X-Process-Time in milliseconds, and httpx2 for weather.

## 4. Data, request flow and lifecycle

- Use SQLModel tables and explicit Pydantic public schemas. Enable foreign keys and appropriate indexes.
- Use a request-scoped session via a yield dependency; never share one session across concurrent kitchen tasks or the lifetime of an SSE stream.
- Initialize engine, seed records and shared async resources in the lifespan/startup pattern supported by the installed FastAPI version. Close shared resources at shutdown.
- Resolve a protected request in order: input parsing -> bearer verification -> trusted user/role lookup -> ownership check where applicable -> transactional domain action -> public response.
- Order creation loads all dishes in one query, calculates integer PKR totals on the server, snapshots names/prices and commits order plus items together.
- Cancellation must use a conditional state update or equivalent transaction; once an order is no longer placed return the specified 409.
- Keep input/output identifiers and response payloads aligned with specs.md §7 and the original tests.

## 5. Async kitchen design

1. Staff calls POST /kitchen/cook. A single committed database claim changes all currently placed orders to paying and returns the claimed IDs and totals. Duplicate staff clicks cannot claim the same order twice.
2. Return HTTP 202 with waiting = newly claimed count; dispatch processing via BackgroundTasks.
3. Get a weather-derived ETA using the shared async HTTP client (50 min if rain, otherwise 30; 5s timeout, fallback 30).
4. Process claimed orders concurrently using an asyncio TaskGroup. Each order has at most three payment attempts with a 2-second per-attempt timeout.
5. Expected PaymentFailed is isolated per order: persist failed and let other orders continue. Handle unexpected errors safely and log sanitized diagnostics; do not silently mark an uncertain payment successful.
6. On payment success persist paid, acquire the application-wide semaphore (default two), persist cooking, simulate cook time, persist delivered plus delivery_minutes and release the slot in finally.
7. Store all changes transactionally with fresh, short-lived sessions; use non-blocking async operations or suitable thread offloading for synchronous SQLModel work inside async functions.

A semaphore is shared across batches within one process. Core deployment runs one worker while loop-based coordination is used; multiple workers require a shared/DB-backed concurrency mechanism. In-process BackgroundTasks are not durable across restarts. Real payment idempotency, job recovery and distributed processing are production concerns, outside the course baseline.

## 6. SSE and reporting design

- Authenticate and authorize before writing headers; missing/foreign orders receive proper HTTP error responses.
- Stream the initial state and changes from committed DB state. Use a fresh read session per update, with a bounded wait/notification mechanism; do not busy-loop or retain a transaction.
- Close on delivered, failed or cancelled. Stop on disconnect, remove subscriptions and handle reconnect by returning current status. If the original tests require observing every transition under rapid updates, preserve ordered events or a suitable equivalent rather than relying solely on polling.
- Use authenticated fetch streaming in the browser to attach the bearer header; never put access tokens in query strings.
- Sales report counts all orders; by_status includes only statuses present. Revenue and best seller use delivered orders only, with dish-name sorting for quantity ties.

## 7. Milestones and dependencies

| ID | Deliverable | Depends on | Exit gate |
|---|---|---|---|
| M0 | Starter inventory and contract verification | — | Starter, pyproject, tests and seed contract identified; document missing inputs |
| M1 | Config, DB init, sessions, middleware, errors, health | M0 | tests/test_1_setup.py |
| M2 | Pydantic validation and public DTOs | M1 | tests/test_2_schemas.py |
| M3 | Public menu and filters | M2 | tests/test_3_menu.py |
| M4 | Accounts, password hashing, JWT, role dependencies | M2, M3 | tests/test_4_auth.py |
| M5 | Orders, ownership, server totals, atomic cancellation | M4 | tests/test_5_orders.py |
| M6 | Payment retries, weather, kitchen and concurrency | M5 | tests/test_6_kitchen.py |
| M7 | SSE, sales report, integrated web UI | M6 | Original full suite (67 tests), manual demo |
| B1 | Staff menu management | M7 | New authorization and CRUD tests |
| B2 | Dish upload | B1 | New upload safety tests |
| B3 | Account lockout | M7 | New lockout and enumeration resistance tests |
| B4 | WebSocket chat | M7 | New room authorization tests |
| B5 | Read-only MCP menu | M7 | New tool privacy and output tests |
| D1 | Docker | M7 | Container smoke test |
| D2 | PostgreSQL/Supabase | M7 | Migration and persistence tests |
| D3 | Refresh tokens and CI | M7 | Rotation/revocation, CSRF and CI tests |

M0 is a preparatory gate added by this plan, not an eighth course milestone. Do not replace an existing suite or mark a milestone passed if its test file is absent.

## 8. Frontend integration

Use the provided web application first. Confirm the public menu, account forms, cart, order placement, personal order list, cancellation, staff start-cooking and sales report are connected to actual endpoints, with loading/empty/error states and real SSE updates. Role-based navigation is for usability only; all permission checks remain server-side.

If the user explicitly chooses React, preserve the FastAPI API paths and build a separate client with TypeScript and Tailwind. Configure explicit CORS origins or an appropriate same-origin deployment. Do not expand the core scope to implement an all-orders API absent from the starter. Staff can monitor authorized order details; any bulk kitchen board requires a documented extension.

## 9. Verification strategy

- Bootstrap with the starter's documented setup; commonly uv sync, copy .env.example to .env, supply secure local values, uv run fastapi dev.
- Run a milestone's original test file after implementation, then all previous original tests as regression. Use uv run pytest tests/test_N_name.py -x for focused debugging and uv run pytest for the full suite.
- Preserve original test files and expectations. Additional tests belong in separate files and should cover race conditions, ownership, expired/tampered tokens, cross-order SSE, retries, concurrency and report correctness.
- Test fixtures use isolated SQLite storage, controlled payment outcomes and mocked weather transport. No actual external network or payments.
- Run static/lint/types checks only if configured; do not claim a check ran when tooling is absent. Check all new Python files import/compile.
- Record commands, exit codes, counts, environment assumptions and known limitations for each milestone. Never claim 67/67 from the documentation alone.

### End-to-end release gate
1. Start fresh with safe local environment values; confirm /health and /docs.
2. Register two customers, verify login and role boundaries.
3. Place an order; inspect total against DB prices; verify customer B cannot read/cancel/stream customer A's order.
4. Log in as staff; begin cooking; observe real SSE status change; verify duplicate start does not double-process.
5. Demonstrate payment failure or cancellation using simulated data.
6. Confirm report totals include delivered orders only.
7. Run full tests, verify no secrets tracked, update README and capture screenshots or a short demo video.

## 10. Risks and resolution

| Risk | Mitigation |
|---|---|
| Starter contract drift | Reconcile planning prose with the supplied starter and unchanged 67-case suite |
| Version-specific API unsupported | Inspect locked dependencies and official docs; preserve observable behavior |
| Double claiming/cancelling | Atomic conditional DB updates and race tests |
| Payment timeout or retry overlap | Bounded attempts and isolated failures; use simulated provider only |
| More than two active stoves | Shared application-wide semaphore; single-worker baseline |
| SQLite concurrency contention | Short transactions/sessions, no long-held locks, test overlapping requests |
| Async code blocks event loop | Async HTTP and safe offloading of synchronous blocking work |
| SSE event loss or leaked sessions | Ordered updates, bounded waits, disconnect cleanup, fresh reads |
| Leaked private fields or foreign orders | Explicit response models, server-side authorization and tests |
| Over-engineering | Complete M1–M7 before bonus and production work |

## 11. Submission package

Core repository, README with run/test instructions, original tests unchanged, specs.md, plan.md, tasks.md, AGENTS.md, .env.example (placeholders only), and screenshots/video demonstrating one complete order. Docker, cloud PostgreSQL and extra frontend work remain optional.

Do not treat this planning document as evidence that any implementation or acceptance test has already passed.
