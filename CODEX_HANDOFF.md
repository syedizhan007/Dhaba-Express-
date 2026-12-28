# Dhaba Express Online — Codex handoff (28 December 2026)
 
## Start here
The owner, Syed Izhan, wants to continue the existing course capstone, not rebuild it. Pull the latest `main` from [syedizhan007/Dhaba-Express-](https://github.com/syedizhan007/Dhaba-Express-). Inspect `git status` first and preserve any uncommitted local work; do not reset or force-push. Read `AGENTS.md`, `specs.md`, `plan.md`, `tasks.md`, and `README.md` before editing. Older local checkouts and earlier Codex chats may describe a different implementation; the current GitHub main is authoritative for deployed code.

- Live demo: https://dhaba-express-izhan.vercel.app/
- OpenAPI: https://dhaba-express-izhan.vercel.app/docs
- Health endpoint: https://dhaba-express-izhan.vercel.app/health
- Latest functional change: [5ad390b](https://github.com/syedizhan007/Dhaba-Express-/commit/5ad390b2d221a224da40d02974a84df9f3e38622), checkout/registration validation.
- Previous completed course source: commit `41a1a90dc3ae30678b27cfabf0088b93325077b9` (73 passing tests). Deployment readiness fixes preserve this implementation.
- GitHub main is connected to the existing Vercel project; normal pushes to main automatically trigger a production deployment. This was tested with a README commit and the checkout fix. Do not create duplicate hosting projects.

## What is implemented and verified
- Python FastAPI, Pydantic v2, SQLModel, Argon2 password hashing, JWT/OAuth2 bearer auth, customer/staff roles; no replacement of the course stack.
- Registration/login, menu filtering, shopping cart, order placement/cancellation, kitchen processing, simulated payment retries, weather-based delivery estimates, SSE status tracking, and staff sales report. Customer order ownership is enforced on the server.
- Local SQLite remains supported. Vercel production uses a **separate Neon PostgreSQL Free** database, `dhaba-express-db`. Supabase could not create a new free project because of the free active-project limit; the owner selected Neon. Do not switch databases or modify unrelated projects without explicit approval.
- PostgreSQL URL normalization and psycopg, bounded connection pool and disabled prepared statements for hosted pooler compatibility; transaction-scoped advisory lock at startup; RLS enabled on the existing application tables; persistent order-event journal. Each committed status transition gets an event. Hosted SSE polls persisted events, does not hold an auth/database session across the entire stream, and reconnects in the frontend. Hosted kitchen batch is bounded. Local file logging preserved; Vercel logs to stdout rather than trying to write inside the read-only deployment.
- Vercel configuration stored in `vercel.json` and `pyproject.toml`. Sensitive `DATABASE_URL`, `SECRET_KEY`, and `STAFF_PASSWORD` are configured in Vercel, never in GitHub. Staff identity is `owner`; do not expose the password, tokens, or connection strings. Demo customers can register without real personal data. Hosted demo uses simulated payments; no actual money changes hands.
- Full production smoke test: register, login, authenticated menu, place fictional order, staff cook, SSE observed placed → paying → paid → cooking → delivered, staff report and persisted PostgreSQL row/event journal; customer access to staff reports correctly denied. A later valid customer order also succeeded.
- Checkout HTTP 422 follow-up: the API intentionally requires 1–10 distinct dishes, max 20 per quantity, trimmed fictional address 10–200 characters, note <=200. Do not weaken validations. Added client-side guidance; disabled empty-cart checkout; sample address button; inline checkout feedback; username/password length/format validation before request; success message remains clear if history refresh fails. Tested the **actual live browser**: register, empty cart disabled, add Chai, sample address, place order, verify order history, cancel only the fictional test order. No unrelated orders were cancelled.
- Regression suite: **75 passed**, including all **67 unchanged original course tests**, six earlier added tests, and two deployment-readiness tests. Run `uv run pytest -q` and `node --check app/static/app.js` after relevant changes.

## Remaining limitations / next steps
This is a learning/portfolio demo on free hosting, not a commercial production restaurant. Serverless FastAPI BackgroundTasks and the in-process semaphore are not durable distributed workers or a global two-stove limit. A killed/restarted function may strand in-progress work. Do not claim crash recovery, a durable queue, or production-grade scaling unless implemented and tested. Future work should preserve course requirements and avoid paid infrastructure without approval.
 
The database contains fictional smoke-test records; do not delete or alter existing orders/accounts without the owner's specific approval. Do not try to send real orders or payments. Keep personal information out of demo data. The owner's actual remaining course presentation/assessment is still their responsibility.

For the next requested change: inspect the latest source and Git diff, preserve the original tests, make focused edits, run tests, verify through the browser and relevant API endpoints, push only approved changes, wait for the Vercel deployment to be Ready, and share any unresolved limitations. **Wait for the owner to tell you what to do next.**
