# AGENTS.md — Dhaba Express Online

Instructions for developers and coding agents working in this project. Follow these rules within the scope of repository work and applicable user instructions.

## 1. Mission and sources of truth

Build the course capstone using Python and FastAPI. The required user journey is register -> login -> menu -> order -> staff kitchen -> live status -> delivered -> sales report.

Read before editing:
- specs.md: required product behavior, security, API contracts and acceptance criteria.
- plan.md: architecture, module responsibilities and milestone sequence.
- tasks.md: implementation checklist and verification gates.
- Original course PDF, source starter, README, pyproject.toml, lockfile and original tests where available.

Course starter and original tests determine exact public contracts not specified by the PDF (names, seed rows, fields, timing header, status codes). If sources disagree, report the conflict and follow the clarified course contract; never edit original tests merely to make them pass.

The original Python starter and all seven course test modules are present here. They collect 67 cases. Keep them unchanged and report actual test results. Verified starter contracts take precedence over older planning prose: passwords are 8–64 characters; the models have no cost_price or updated_at; OrderItem stores line_total; item_count sums quantities; by_status is sparse; X-Process-Time is milliseconds; weather uses httpx2.

## 2. Stack and architectural constraints

- Backend: Python, FastAPI, Uvicorn. Do not migrate to Express/Node.js or replace SQLModel/Pydantic with JavaScript equivalents.
- Pydantic v2 and pydantic-settings for typed request/response and environment validation.
- SQLModel + SQLite for core; PostgreSQL/Supabase is optional after core.
- pwdlib Argon2, PyJWT, OAuth2 bearer access tokens.
- FastAPI BackgroundTasks, asyncio TaskGroup and shared Semaphore for kitchen work.
- Shared async HTTP client for weather; SSE for live status.
- pytest and FastAPI TestClient; use the original course's uv workflow.
- The provided frontend is the default. React/TypeScript/Tailwind is optional if the user chooses it; retain API behavior.
- Inspect installed/locked versions and starter imports before choosing version-specific lifespan, SSE, HTTP client or MCP APIs. Do not invent methods or silently change versions.

Keep modules small and focused. Use APIRouter per domain, Pydantic schemas for boundaries, Depends for DB/auth/ownership, services for domain logic and explicit response models. Preserve starter's existing structure and interfaces where possible. Do not duplicate application implementations or create unrelated features.

## 3. Security invariants

### Secrets and authentication
- Never store, log, return or commit actual secret keys, passwords, hashes or tokens. Use typed server env settings and safe .env.example placeholders. Keep .env, local DB files and test artifacts untracked.
- Hash passwords with Argon2. Use dummy-hash verification for unknown usernames and the same generic 401 response for invalid credentials. Do not claim exact timing equality.
- Verify JWT signature, allowed algorithm and expiration; resolve identity and role using trusted server state. Return 401 for missing/invalid/expired credentials; include WWW-Authenticate: Bearer.
- Public registration always assigns customer role; staff is provisioned through trusted configuration, never client input.
- Return 403 for authenticated users lacking required role. Return 404 (never 403) for protected access to another customer's individual order, cancellation or SSE stream. Staff may access any individual order. Enforce authorization before streaming/performing side effects.
- Use explicit CORS allowlists for cross-origin clients, not wildcard authenticated access. CORS is not authentication.

### Input/output boundaries
- Validate bodies, query filters and path IDs using Pydantic/FastAPI. Reject unknown menu filters and duplicate dish IDs. Preserve starter's validation error shape.
- Never trust client price/total/role/user ID/order status. Calculate totals with database prices; ownership comes from verified identity. Ignore or reject spoofed fields as required by original schemas, but never use them.
- Return explicit public response models. Do not expose password hashes, cost_price, internal availability in public menu responses, private lock metadata or secrets.
- Do not reveal exception stack traces to clients. Centralize domain errors with safe messages and correct codes.
- Use SQLModel/parameterized SQL. Never interpolate user input into SQL.
- Render user text safely and avoid injecting unsanitized HTML.
- Keep browser access tokens in memory by default; never include tokens in URL query strings. Production cookie auth requires CSRF/origin protection.
- If uploads are selected, verify actual image content/type/size, safe generated names and path confinement. If MCP is selected, independently enforce tool-level privacy/authorization; REST middleware is not enough.

## 4. Order integrity and async rules

- Allowed state transitions: placed->paying->paid->cooking->delivered; paying->failed; placed->cancelled. Terminal states are delivered, failed, cancelled.
- Create order and item snapshots atomically; use one query for requested dishes; validate every dish exists and is available.
- Cancel only while placed using a conditional/atomic update. Return 409 for conflicting states.
- Claim placed orders using one atomic, committed DB operation returning claimed IDs. Two staff clicks or a concurrent cancel must not double-claim or overwrite state.
- POST /kitchen/cook is staff-only and returns 202 with newly claimed count immediately; actual work runs after response.
- Simulated payment only: at most three total attempts, 2s per attempt; expected permanent payment failure affects only that order. No real money, keys or third-party payment requests.
- Use one shared semaphore per application event loop with default two stove slots, across overlapping batches in the single-worker deployment. Acquire/release safely with finally or context manager.
- Use a shared lifespan-managed async HTTP client for weather (5s timeout; rain 50, dry/error 30). Do not rely on live weather in tests.
- Persist each state in short transactions. Use isolated sessions per operation/task; never reuse a session across concurrent tasks or an entire SSE connection.
- In async endpoints/workers, avoid blocking HTTP or long synchronous SQL calls; use compatible async APIs or safe thread offloading.
- In-process BackgroundTasks and a process-local semaphore are educational single-worker mechanisms, not durable distributed queues. Do not deploy multiple workers with a misleading global two-stove promise. Document limitations and ask before introducing distributed infrastructure.

## 5. Live updates and sales

- SSE authenticates and authorizes before sending stream headers. Emit the current status and ordered committed changes through the process-local status journal; reconnect reads current database state.
- Close on all terminal states and disconnect. Stop subscriptions/polling cleanly and avoid high-frequency busy loops. Reconnect returns current state.
- Browser uses bearer-authenticated fetch streaming or another secure supported mechanism; never URL tokens or frontend fake timers for status transitions.
- Sales is staff-only. Count all orders; by_status includes only statuses present, per the supplied tests. Revenue and best seller use delivered orders only; break quantity ties by dish name.

## 6. Coding conventions

- Match existing starter conventions; use type annotations and concise, readable functions. Prefer standard library and existing dependencies to unnecessary packages.
- Use explicit imports and documented public APIs. Do not suppress type errors or hide unexpected exceptions.
- Keep business logic out of HTTP parsing and browser component state; avoid excessive abstraction for a course project.
- Use UTC timestamps, integer PKR prices, short DB transactions and explicit response schemas.
- Register fixed routes before potentially conflicting parameterized routes. Mount static catch-all after API routes.
- Use appropriate statuses (201 create, 202 background acceptance, 204 no body when specified, 400 domain bad request, 401 authentication, 403 role, 404 missing/foreign, 409 conflict, 422 validation).
- Follow specs.md on input formats, path names and defaults; do not silently add new public endpoints, fields, billing features or roles.
- Keep UI responsive and accessible with meaningful error/loading/empty/live reconnect states. Do not display raw tokens, stack traces or internal telemetry.

## 7. Implementation workflow

1. Review relevant milestone requirements and task IDs. Inspect git status and existing project files; preserve user edits.
2. Complete M0 before course-aligned coding. If starter/tests are missing, ask the user or clearly mark standalone work as separately approved.
3. Work M1 through M7 in order. Implement one complete slice at a time; avoid placeholders posing as functional routes.
4. Run the appropriate original test suite and prior regression tests. Add separate targeted tests for new invariants without changing original expectations.
5. Review diffs, safe defaults, permissions and error handling. Record actual verification commands, exit codes and pass/fail/skip counts in task progress.
6. Mark only verified task checkboxes complete. If checks cannot run, report why and leave gate unchecked.
7. Complete bonus features only after required scope works and user chooses the bonus; production extras are optional.
8. Do not deploy, push, perform destructive DB operations, or use actual credentials/network without relevant user authorization.

Suggested commit subject when commits are authorized: M5: implement atomic order cancellation and ownership guard. Include the task IDs and verified tests in progress summaries.

## 8. Verification commands and gates

Use the starter README's commands when different. Typical commands:

| Scope | Command |
|---|---|
| Dependencies | uv sync |
| Start locally | uv run fastapi dev |
| M1 | uv run pytest tests/test_1_setup.py |
| M2 | uv run pytest tests/test_2_schemas.py |
| M3 | uv run pytest tests/test_3_menu.py |
| M4 | uv run pytest tests/test_4_auth.py |
| M5 | uv run pytest tests/test_5_orders.py |
| M6 | uv run pytest tests/test_6_kitchen.py |
| Full core and regression | uv run pytest |

Use -x to stop focused debugging at the first failure. Verify original test file paths before invocation. The PDF says 67 original tests, not their individual counts. Use isolated temporary SQLite DBs, dependency overrides, mock weather transport and deterministic simulated payment fixtures; no real network, payment or destructive production actions. Restore dependency overrides after tests. Run configured lint/static/type checks if available.

## 9. Definition of done

- The original 67 tests are supplied and run successfully; record actual evidence, plus separately report new tests.
- Full manual journey works with customer/staff sessions, including real SSE updates and sales report. Verify cross-user access denial, duplicate cooking prevention and payment failure behavior.
- No sensitive data in git, client response, UI or logs.
- README documents setup, env variables, startup, tests, architecture and educational limitations.
- tasks.md checkboxes reflect verified work. Report remaining defects, assumptions, optional features skipped and test limitations.
- Repository link and demo screenshots/video ready for submission when requested. Developer must be able to explain the code, not merely generate it.

This file is an operating guide, not proof that the project has been implemented.
