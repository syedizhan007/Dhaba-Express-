# Dhaba Express Online

![Python 3.12+](https://img.shields.io/badge/Python-3.12%2B-3776AB?logo=python&logoColor=white)
![FastAPI 0.169.1](https://img.shields.io/badge/FastAPI-0.169.1-009688?logo=fastapi&logoColor=white)
![Tests: 73 passing](https://img.shields.io/badge/Tests-73%20passing-2E7D32)
![SQLite](https://img.shields.io/badge/Database-SQLite-003B57?logo=sqlite&logoColor=white)

A full-stack restaurant ordering and kitchen management system built for the **FastAPI From First Route to Dhaba Express Online** course capstone. Customers order from a responsive web page and follow committed order status changes live. Staff run the simulated kitchen and review delivered-order sales. The application preserves the supplied Python starter and all 67 original course tests.

## Features

- Customer registration, Argon2 password hashing, JWT login, and role-based access.
- Available-only menu with price, spice, and name filters.
- Cart, server-priced checkout, item price snapshots, personal order history, and placed-only cancellation.
- Atomic kitchen claiming, simulated payment with bounded retries, and two concurrent stove slots.
- Weather-derived delivery estimate with a safe fallback.
- Bearer-authenticated Server-Sent Events (SSE) for ordered, live status updates.
- Staff sales report with delivered-only revenue and best seller.
- Accessible, responsive HTML/CSS/JavaScript interface with in-memory bearer tokens.

## Technology stack

| Layer | Technology |
|---|---|
| API | Python 3.12+, FastAPI, Uvicorn |
| Validation and settings | Pydantic v2, pydantic-settings |
| Persistence | SQLModel, SQLite (local) or PostgreSQL (hosted) |
| Authentication | pwdlib Argon2, PyJWT, OAuth2 bearer tokens |
| Background work | FastAPI BackgroundTasks, `asyncio.TaskGroup`, shared semaphore |
| External HTTP and live updates | `httpx2` async client, Open-Meteo, SSE |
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
  status_updates.py                     Ordered SSE notifications for live subscribers
  routers/                              Menu, auth, orders, kitchen, reports
  static/                               Responsive customer and staff interface
tests/
  test_1_setup.py ... test_7_live.py    Unchanged course tests (67 cases)
  test_security_concurrency_extra.py    Six additional invariant tests
submission/screenshots/                 Verified customer and staff demo captures
```

`specs.md`, `plan.md`, `tasks.md`, and `AGENTS.md` document the course contract, design, verified progress, and project rules.

## Workflows

**Customer:** register → log in → filter menu → add dishes → enter address → place order → watch SSE updates → see delivery estimate. Customers can list their own orders and cancel only while an order is `placed`.

**Staff:** log in with the server-provisioned account → start cooking all newly placed orders → see the claimed count → refresh the sales report. Staff may access an individual order, but public registration can never grant the staff role.

## API

Interactive OpenAPI documentation is available at `/docs` after startup.

| Method | Path | Access | Purpose |
|---|---|---|---|
| GET | `/health` | Public | Database-backed health check |
| GET | `/menu`, `/menu/{dish_id}` | Public | Available dishes and filters |
| POST | `/auth/register`, `/auth/token` | Public | Customer signup and OAuth2 form login |
| GET | `/auth/me` | Authenticated | Current public user profile |
| POST | `/orders` | Customer | Server-priced order creation |
| GET | `/orders` | Authenticated | Own orders with status and pagination filters |
| GET | `/orders/{order_id}` | Owner or staff | Individual order |
| POST | `/orders/{order_id}/cancel` | Owner or staff | Atomic placed-only cancellation |
| GET | `/orders/{order_id}/events` | Owner or staff | Authenticated SSE status stream |
| POST | `/kitchen/cook` | Staff | Claim placed orders; return HTTP 202 |
| GET | `/reports/sales` | Staff | Status counts and delivered-only sales |

Login accepts form fields `username` and `password`; protected routes use `Authorization: Bearer <token>`. Errors use FastAPI's structured 422 response or a domain `{"detail": "message"}` response. Exact field and status contracts follow the supplied starter and unchanged tests.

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

Final local verification on **2026-12-28**: **73 passed, 0 failed, 0 skipped**. This includes **67 unchanged original course tests** and **six separate security, concurrency, and workflow tests**. All seven original test files were byte-compared with the supplied course ZIP and matched. `node --check app/static/app.js` and `uv run python -m compileall -q app` passed.

The browser journey was checked with customer and staff sessions. Desktop (1280px), tablet (768px), and mobile (390px) screens had no horizontal overflow. Form labels, keyboard focus, live errors, and contrast were checked. The spicy badge measured 5.24:1 after correction.

## Security and limits

Passwords are Argon2-hashed; JWTs are signed and expiring. Roles come from trusted server state. Another customer's individual order, cancellation route, and SSE stream return 404. Staff-only actions return 403 to customers. Prices and ownership are computed on the server; public response schemas exclude internal fields. Order cancellation and kitchen claiming use conditional database updates. Browser tokens stay in memory, and login fields are cleared after successful authentication.

This is an educational **single-worker** application. The stove semaphore and background tasks are process-local; they do not coordinate across workers or recover pending jobs after a process crash. The SSE notification journal is persisted in SQL and reads committed changes across instances. SSE reconnects return the latest committed database status. Weather errors use a 30-minute fallback. Payment is simulated; no real charges occur. The staff report refreshes on request. Optional production extensions are documented in `specs.md` and `tasks.md`.

## Credits and course attribution

- **Syed Izhan** — project developer and repository owner.
- **OpenAI Codex** — AI-assisted development, implementation, debugging, testing, and documentation.
- **Course materials** — *FastAPI From First Route to Dhaba Express Online* handout, supplied starter code, frontend, and original 67-test suite. The course starter did not include a license file; this repository does not assert a new license over those materials.
