# Dhaba Express Online

![Python 3.12+](https://img.shields.io/badge/Python-3.12%2B-3776AB?logo=python&logoColor=white)
![FastAPI 0.169.1](https://img.shields.io/badge/FastAPI-0.169.1-009688?logo=fastapi&logoColor=white)
![Tests: 87 passing](https://img.shields.io/badge/Tests-87%20passing-2E7D32)
![SQLite and PostgreSQL](https://img.shields.io/badge/Database-SQLite%20%2B%20PostgreSQL-003B57?logo=postgresql&logoColor=white)

A full-stack restaurant ordering and kitchen management system built for the **FastAPI From First Route to Dhaba Express Online** course capstone. Customers order from a responsive web page and follow committed order status changes live. Staff run the simulated kitchen and review delivered-order sales. The application preserves the supplied Python starter and all 67 original course tests.

## Features

- Customer registration, Argon2 password hashing, JWT login, and role-based access.
- Available-only menu with price, spice, and name filters.
- Cart, server-priced checkout, item price snapshots, personal order history, and placed-only cancellation.
- Atomic kitchen claiming, simulated payment with bounded retries, and two concurrent stove slots.
- Weather-derived delivery estimate with a safe fallback.
- Bearer-authenticated Server-Sent Events (SSE) for ordered, live status updates.
- Staff sales report with delivered-only revenue and best seller.
- Staff menu editing and availability, persistent account lockout, and database-backed dish photos.
- Private order-room messages for customers and staff, plus public read-only MCP menu tools.
- Accessible, responsive HTML/CSS/JavaScript interface with in-memory bearer tokens.

## Technology stack

| Layer | Technology |
|---|---|
| API | Python 3.12+, FastAPI, Uvicorn |
| Validation and settings | Pydantic v2, pydantic-settings |
| Persistence | SQLModel, SQLite (local) or PostgreSQL (hosted) |
| Authentication | pwdlib Argon2, PyJWT, OAuth2 bearer tokens, PostgreSQL/SQLite-backed login lockout |
| Background work | FastAPI BackgroundTasks, `asyncio.TaskGroup`, shared semaphore |
| External HTTP and live updates | `httpx2` async client, Open-Meteo, SSE |
| Optional interfaces | Pillow-validated SQL photos, MCP Streamable HTTP, authenticated order-room polling |
| Frontend | Course-provided HTML/CSS/JavaScript, enhanced for filtering and accessibility |
| Verification | pytest, FastAPI TestClient, mocked weather/payment, `uv` |

## Architecture

```mermaid
flowchart LR
    Browser[Customer and staff browser] -->|JSON + Bearer JWT| API[FastAPI routers]
    API --> Auth[Auth and ownership dependencies]
    API --> Services[Order and report logic]
    Auth --> DB[(SQLite or PostgreSQL via SQLModel)]
    Services --> DB
    API -->|202 Accepted| Kitchen[Background kitchen]
    Kitchen --> Payment[Simulated payment]
    Kitchen --> Weather[Shared async weather client]
    Kitchen -->|Committed transitions| DB
    Kitchen --> Journal[Committed SQL status journal]
    Journal -->|Authenticated SSE| Browser
```

Order states: `placed → paying → paid → cooking → delivered`. A placed order may become `cancelled`; payment exhaustion changes `paying` to `failed`. The database is authoritative for identity, ownership, prices, and status.

## Project structure

```text
app/
  config.py, database.py, main.py       Settings, sessions, startup, middleware
  models.py, schemas.py                 SQLModel tables and public Pydantic schemas
  security.py, errors.py                Authentication, authorization, domain errors
  services.py, kitchen.py               Weather, payment, kitchen orchestration
  photos.py, menu_mcp.py                Image validation and public read-only tools
  status_updates.py                     Ordered SSE notifications for live subscribers
  routers/                              Menu, staff menu, auth, orders, kitchen, reports
  static/                               Responsive customer and staff interface
tests/
  test_1_setup.py ... test_7_live.py    Unchanged course tests (67 cases)
  test_*_extra.py, test_deployment_ready.py  Independent extension and deployment tests
.github/workflows/ci.yml               Locked test and container build checks
Dockerfile, .dockerignore               Optional single-worker local container
submission/screenshots/                 Verified customer and staff demo captures
```

`specs.md`, `plan.md`, `tasks.md`, and `AGENTS.md` document the course contract, design, verified progress, and project rules.

## Workflows

**Customer:** register → log in → filter menu → add dishes → enter address → place order → watch SSE updates → see delivery estimate. Customers can list their own orders and cancel only while an order is `placed`.

**Staff:** log in with the server-provisioned account → manage dishes and photos → start cooking newly placed orders → see the claimed count → refresh the sales report. Staff may join an individual order room, but public registration can never grant the staff role.

**Order room:** a customer opens Chat on an owned order; staff open the room by order ID. Messages are stored in SQL and refreshed every three seconds. This works across Vercel instances without a persistent WebSocket connection.

## API

Interactive OpenAPI documentation is available at `/docs` after startup.

| Method | Path | Access | Purpose |
|---|---|---|---|
| GET | `/health` | Public | Database-backed health check |
| GET | `/menu`, `/menu/{dish_id}` | Public | Available dishes and filters |
| GET | `/menu/{dish_id}/photo` | Public | Validated photo of an available dish, if present |
| GET, POST | `/staff/menu` | Staff | List all dishes or add one |
| PATCH | `/staff/menu/{dish_id}` | Staff | Edit name, price, spice or availability |
| POST, GET | `/staff/menu/{dish_id}/photo` | Staff | Upload or inspect a dish photo |
| POST | `/auth/register`, `/auth/token` | Public | Customer signup and OAuth2 form login |
| GET | `/auth/me` | Authenticated | Current public user profile |
| POST | `/orders` | Customer | Server-priced order creation |
| GET | `/orders` | Authenticated | Own orders with status and pagination filters |
| GET | `/orders/{order_id}` | Owner or staff | Individual order |
| POST | `/orders/{order_id}/cancel` | Owner or staff | Atomic placed-only cancellation |
| GET | `/orders/{order_id}/events` | Owner or staff | Authenticated SSE status stream |
| GET, POST | `/orders/{order_id}/chat` | Owner or staff | List or send order-room messages |
| POST | `/kitchen/cook` | Staff | Claim placed orders; return HTTP 202 |
| GET | `/reports/sales` | Staff | Status counts and delivered-only sales |
| POST | `/mcp/` | Public | Stateless MCP tools: `list_available_dishes`, `get_available_dish_price` |

Login accepts form fields `username` and `password`; protected routes use `Authorization: Bearer <token>`. Errors use FastAPI's structured 422 response or a domain `{"detail": "message"}` response. Exact field and status contracts follow the supplied starter and unchanged tests.

The staff menu rejects duplicate names regardless of case. Photo uploads accept JPEG, PNG or WebP with matching content, at most 1 MB and 2000 pixels per side. Images are re-encoded without client filenames and stored in SQL with UUID identifiers; public photos are available only for available dishes. The MCP endpoint has no order, user, or write tools and validates input independently of REST authentication.

## Install and run

1. Install Python 3.12+ and [`uv`](https://docs.astral.sh/uv/).
2. From the repository root, install locked dependencies: `uv sync`.
3. Copy `.env.example` to `.env` (`Copy-Item .env.example .env` in PowerShell; `cp .env.example .env` on macOS/Linux).
4. Generate a local secret with `uv run python -c "import secrets; print(secrets.token_hex(32))"`. Put it in `.env` as `SECRET_KEY` and replace `STAFF_PASSWORD` with a strong local value.
5. Run `uv run fastapi dev`. Open [the web page](http://127.0.0.1:8000/) or [API docs](http://127.0.0.1:8000/docs).

Use invented names and addresses for demonstrations. `.env`, `db/`, logs, caches, and virtual environments are ignored by Git.

### Environment configuration

| Variable | Purpose | Starter default/example |
|---|---|---|
| `SECRET_KEY` | JWT signing key; required, at least 32 characters | Replace placeholder |
| `STAFF_USERNAME`, `STAFF_PASSWORD` | Trusted staff bootstrap credentials | `owner`; replace password |
| `DATABASE_URL` | SQLModel database URL | `sqlite:///./db/dhaba.db` |
| `TOKEN_MINUTES` | Access-token lifetime | `30` |
| `STOVES`, `COOK_SECONDS` | Process-local kitchen capacity and simulated time | `2`, `2` |
| `PAYMENT_TIMEOUT`, `PAYMENT_FAIL_RATE`, `PAYMENT_MAX_DELAY` | Simulated payment behavior | `2`, `0.2`, `3` |
| `CITY_LAT`, `CITY_LON` | Weather estimate location | Karachi coordinates in `.env.example` |

Settings also support `WEATHER_URL`, `POLL_SECONDS`, and `EVENTS_MAX_SECONDS`; see `app/config.py`. Production deployments must provide their own secrets through environment settings.

## Live Vercel deployment

**Live demo:** https://dhaba-express-izhan.vercel.app/  
**Interactive API docs:** https://dhaba-express-izhan.vercel.app/docs  

The application uses the native FastAPI entrypoint `app/main.py` and `vercel.json`. The dedicated `dhaba-express-db` Neon Free PostgreSQL database is connected through Vercel Marketplace. Local development and course tests continue to use SQLite. The GitHub repository is connected to the Vercel project for automatic deployments. Do not point deployment credentials at another application's database.

Set these server-side environment variables in Vercel, without committing values:
`DATABASE_URL` (PostgreSQL connection string, SSL required), `SECRET_KEY`
(random 64-character secret), `STAFF_USERNAME`, `STAFF_PASSWORD` (unique strong
password), `EVENTS_MAX_SECONDS=40`. The database role must own the new tables.
The app enables row-level security on PostgreSQL tables; the FastAPI backend's trusted database role is the only intended data path. Never publish database credentials, staff
credentials, or real customer data. Local SQLite remains the default.

Hosted PostgreSQL claims at most eight orders per kitchen click to bound demo
execution time. Staff can click again for remaining orders. On Vercel, logs are streamed to platform logs rather than written to the read-only deployment filesystem.

New tables for login attempts, dish photos, and order-room messages are created on startup. Existing users, dishes, orders, and journal rows are retained. For a real production rollout, use reviewed database migrations rather than relying on `create_all`. The database role needs permission to create these tables and enable row-level security on them.

### CI and optional container

GitHub Actions runs the locked test suite, Python/JavaScript syntax checks, and a Docker build on pushes and pull requests. The optional Docker image runs one Uvicorn worker as a non-root user. Pass `SECRET_KEY` and `STAFF_PASSWORD` at runtime and mount persistent storage for local SQLite; never bake credentials into the image. The container is not the Vercel deployment method.

CI also scans committed secrets and audits the lockfile. The audit has one scoped exception for Pillow's unfixed `GHSA-rr9w-vmjp-9cg9` ImageMath advisory; this application does not import ImageMath. Revisit that exception when Pillow publishes a fix.

**Verified on 28 December 2026:** Vercel production deployment `3a24fe1` returned healthy, served HTML/CSS/JS, and passed registration, login, menu filtering, staff-only report authorization, test order placement, staff kitchen start, SSE (`placed → paying → paid → cooking → delivered`), and sales reporting. The synthetic Rs 80 order and all five committed status events were confirmed in Neon PostgreSQL; all five application tables have row-level security enabled. All 75 local tests passed, including the 67 original course tests. The synthetic test order remains in the portfolio demo database. This course implementation still uses process-local BackgroundTasks
and stove semaphores; a durable queue and distributed stove coordination are
required before real restaurant use. No real payment or food delivery occurs.

## Screenshots

These images use invented demo data and show the actual application:

| Customer | Staff |
|---|---|
| ![Customer placed an order](submission/screenshots/customer-placed.jpg) | ![Staff kitchen before processing](submission/screenshots/staff-kitchen-ready.jpg) |
| ![Customer order delivered](submission/screenshots/customer-delivered.jpg) | ![Staff delivered-order sales report](submission/screenshots/staff-sales.jpg) |

![Customer interface on mobile](submission/screenshots/customer-mobile.jpg)

## Tests and verification

```bash
uv run pytest -q -p no:cacheprovider
```

Latest local verification on **2026-12-28**: **87 passed, 0 failed, 0 skipped**. This includes **67 unchanged original course tests** and **20 separate extension/deployment tests**. The intermittent two-stove test also passed 12 consecutive focused runs after the status-write optimization. All seven original test files were previously byte-compared with the supplied course ZIP and matched. `node --check app/static/app.js` and `uv run python -m compileall -q app` passed. [GitHub Actions run 52270681837](https://github.com/syedizhan007/Dhaba-Express-/actions/runs/52270681837) passed the same 87 tests, secret scan, syntax checks, scoped dependency audit, and Docker build.

The Vercel production deployment for commit `23e6e66` is Ready at [the live demo](https://dhaba-express-izhan.vercel.app/). A fictional customer account completed registration, login, menu filtering, order placement, order-room messaging, an authenticated SSE initial event, and cancellation of its own demo order. Customer access to staff menu and sales routes returned 403. The public MCP endpoint successfully listed and called its read-only menu tools. Staff menu editing, chat, and kitchen start were verified locally; the new hosted staff/photo workflow has not yet been checked with a production staff sign-in.

The browser journey was checked with customer and staff sessions. Desktop (1280px), tablet (768px), and mobile (390px) screens had no horizontal overflow. Form labels, keyboard focus, live errors, and contrast were checked. The spicy badge measured 5.24:1 after correction.

## Security and limits

Passwords are Argon2-hashed; JWTs are signed and expiring. Roles come from trusted server state. Another customer's individual order, cancellation route, and SSE stream return 404. Staff-only actions return 403 to customers. Prices and ownership are computed on the server; public response schemas exclude internal fields. Order cancellation and kitchen claiming use conditional database updates. Browser tokens stay in memory, and login fields are cleared after successful authentication.

Five failed passwords lock a known account for one minute; unknown names receive a dummy-hash check and the same generic 401. The lock is database-backed, so it persists across app instances. Order-room reads and writes require ownership or staff authorization; messages are rendered as text. Access tokens remain in memory. Refresh cookies and token rotation are deferred to avoid adding a persistent browser credential without the required CSRF and replay design.

This is an educational **single-worker** application. The stove semaphore and background tasks are process-local; they do not coordinate across workers or recover pending jobs after a process crash. The SSE notification journal is persisted in SQL and reads committed changes across instances. SSE reconnects return the latest committed database status. Weather errors use a 30-minute fallback. Payment is simulated; no real charges occur. The staff report refreshes on request. Optional production extensions are documented in `specs.md` and `tasks.md`.

Order-room chat uses three-second polling because there is no durable chat broker; it is not a WebSocket service. The public MCP host allowlist is configured for localhost and the production demo domain, so another deployment domain needs an explicit allowlist update. IP-wide login rate limiting and refresh-token cookies are deferred; access tokens remain short-lived and in memory. Docker was not available on the authoring machine, so container startup awaits CI and a separate runtime smoke test.

## Credits and course attribution

- **Syed Izhan** — project developer and repository owner.
- **OpenAI Codex** — AI-assisted development, implementation, debugging, testing, and documentation.
- **Course materials** — *FastAPI From First Route to Dhaba Express Online* handout, supplied starter code, frontend, and original 67-test suite. The course starter did not include a license file; this repository does not assert a new license over those materials.
