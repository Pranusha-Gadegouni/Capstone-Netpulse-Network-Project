# NetPulse Network Project

A small FastAPI modular monolith with route, service, repository, and event responsibilities. Device records and alerts are stored in SQLite at `netpulse.db` and persist across server restarts.

Hands-on 9 security observations and baseline results are documented in [SECURITY_ASSESSMENT.md](SECURITY_ASSESSMENT.md). The user table is additive; back up the existing database before applying schema changes.

For the independent Hands-on 8 Django implementation, open
[`django/`](django/) as a separate workspace and follow
its [setup instructions](django/README.md). It uses a separate Django
SQLite database and does not integrate with the FastAPI/React application.

## Run NetPulse

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m uvicorn app.main:app --reload --port 8001
```

API documentation is available at `http://127.0.0.1:8001/docs`.

## Architecture

NetPulse is one deployable modular monolith: a single FastAPI process with clear internal layers.

- **Routes** (`app/routes/`) handle HTTP only: Pydantic validation, response models and calling the service.
- **Service** (`app/services/device_service.py`) holds business rules: registration, lookups, and detecting the online-to-offline transition. It raises `DeviceAlreadyExistsError` and `DeviceNotFoundError` and knows nothing about HTTP.
- **Repository** (`app/repositories/`) owns storage behind the `DeviceRepository` Protocol in `contracts.py`. Hands-on 1-2 used `InMemoryDeviceRepository`; Hands-on 3 swapped in `SQLAlchemyDeviceRepository` through dependency injection without changing service rules.
- **Events** (`app/events.py`) `create_offline_alert` builds the alert and records it only through `repository.save_alert()`. Only the first online-to-offline transition creates an alert; offline registration and repeated offline updates do not.

Domain errors are mapped centrally in `app/main.py`: duplicate devices return 409, unknown devices return 404, and invalid input returns 422.

## Device Summary, Probe and Async Demo

`GET /devices/summary` returns `total_devices`, `online_count`, `offline_count` and sorted unique `device_types`. It is declared before `/devices/{device_id}` so `summary` is not treated as a device ID.

`GET /devices/{device_id}/probe` is a simulated asynchronous check: it returns 404 for unknown devices, waits 0.2 seconds with `asyncio.sleep`, and returns `reachable=true` and `simulated=true`. It never contacts real devices or changes status or alerts.

To compare sequential and concurrent waiting, run from the project root:

```bash
python -m examples.async_probe_demo
```

Three probes run one after another (about 0.6 s), then together with `asyncio.gather` (about 0.2 s).

In Hands-on 1-2 the in-memory repository cleared all devices and alerts whenever the server restarted. Since Hands-on 3, data is stored in `netpulse.db` and survives restarts.

## SQLite Persistence and CRUD Demo

`get_session()` opens one SQLAlchemy session per request, commits once on success, rolls back on any exception and always closes. A status change and its alert are saved in the same transaction. Tests use temporary SQLite files and never touch `netpulse.db`, which is ignored by Git.

Create, Read and Update are available through the API. Delete is demonstrated without a public DELETE endpoint:

```bash
python -m examples.sqlite_crud_demo
```

The script uses a temporary SQLite database and prints each CRUD step.

## Hands-on 9: Authentication

The first application import creates a random local JWT signing secret in the ignored `.env` if no `JWT_SECRET_KEY` is configured. Keep this file private and use a securely managed, stable secret in deployed environments. The local demo uses HTTP and is not production-ready.

Add `DEMO_ADMIN_PASSWORD` and `DEMO_VIEWER_PASSWORD` to the existing `.env` locally, each 12 to 1024 characters. Do not paste passwords into chat, screenshots, or source control. Then run:

```bash
python -m scripts.seed_users
python -m scripts.seed_users
```

The accounts are named `admin` and `viewer`. The first run inserts missing accounts; later runs skip existing usernames without changing their passwords or roles. Back up `netpulse.db` before schema changes. `create_all` adds the users table without replacing devices or alerts. Existing account credentials are not reset by this script.

`POST /auth/login` is public and returns a 30-minute HS256 bearer token. `GET /auth/me` returns a password-free profile. Health and local API documentation remain public; device, alert and analytics reads require either role; registration and status changes require admin. Missing or invalid tokens return 401 with `WWW-Authenticate: Bearer`; insufficient role returns 403. The simulated probe is read-only.

Passwords are one-way Argon2 hashes used for credential verification. JWT signing uses a separate secret to verify token integrity and expiration; signing is not password hashing or encryption. The React app keeps tokens and profiles in memory only. Logout or browser refresh clears the session, requiring a new login. No tokens or passwords are stored in browser storage.

Local CORS permits only `http://localhost:5173` and `http://127.0.0.1:5173`. The development setup has no MFA, refresh tokens, token revocation, password reset, or production rate limiting. Production requires HTTPS, managed secrets, hardened logging and deployment-specific security controls.

## Device List Filters and Pagination

`GET /devices` returns all devices when neither `limit` nor `offset` is provided. Optional `status` and `device_type` filters are supported, along with a case-insensitive `search` across device name, type, and IP address. Results are ordered by `device_id` before pagination. `limit` must be between 1 and 100; if `offset` is supplied without a limit, the default page size is 20.

Examples:

```text
/devices?status=offline
/devices?device_type=router
/devices?search=Cisco
/devices?limit=5&offset=5
```

## Seed Demo Devices

From the project root, run `python scripts/seed_devices.py`. The script adds the 15 Hands-on 5 sample devices to `netpulse.db`, skips rows whose IP address already exists, and reports inserted/skipped counts. Running it again does not duplicate the demo rows or alter existing devices.

## Run the React Dashboard

Keep the FastAPI server running at `http://127.0.0.1:8001`, then open a second terminal:

```bash
cd frontend
npm install
npm run build
npm run dev
```

Open the Vite URL shown in the terminal (normally `http://localhost:5173`). The Vite development proxy forwards `/auth`, `/devices`, `/alerts`, and `/analytics` to the FastAPI service.

The dashboard shows Total, Online and Offline cards and the device inventory. Admins can use **Add Device** to register a device through `POST /devices`; the form validates required fields, shows loading, success and error states, then refreshes the inventory and cards. Search, Status (All/Online/Offline) and Device Type (All/Router/Switch/Server) filters are sent to `GET /devices` as query parameters and work together; **Clear Filters** restores the full inventory. Summary cards always reflect the full inventory, not the filtered rows.

## Hands-on 7: Device and Alert Analytics

`GET /analytics/devices` is a read-only endpoint backed by the existing `devices` and `alerts` SQLite tables. It returns device totals, type/status counts, alert totals and per-device counts, devices with repeated alerts, and the ten most recent alert records. The React dashboard reads this endpoint for its summary cards, device-type stacked bars, repeated-alert list, and latest-alert cards; it shows explicit loading, empty, and error states.

To demonstrate repeat alerts using existing devices, back up the database and seed marked demo alerts:

```bash
python -m scripts.seed_demo_alerts
```

The script checks that the current database already has the expected `devices` and `alerts` columns and does not create or replace tables. Before writing, it creates a SQLite-consistent backup in the ignored `local-backups/` directory. Seeded messages start with `DEMO-HO7:`; a second run skips existing matching demo alerts. To remove only those marked records, run:

```bash
python -m scripts.seed_demo_alerts --cleanup
```

Cleanup also makes a new backup first and leaves operational alerts and device rows unchanged. To use another existing database, pass `--database /path/to/netpulse.db`; to choose a backup directory, pass `--backup-dir /path/to/backups`.

The alert analytics use a `LEFT OUTER JOIN` so devices without alerts remain visible, an `INNER JOIN` plus `GROUP BY`/`HAVING` for repeated-alert devices, and a latest-alert subquery ordered by timestamp and ID. SQLite indexes on `alerts.device_id` and `(timestamp, id)` support these join and latest-event query patterns. `EXPLAIN QUERY PLAN` confirmed both joins use `ix_alerts_device_id` and the latest-alert ordering uses `ix_alerts_timestamp_id` instead of a temporary sort.

## Evidence Screenshots

The ordered evidence set is grouped in `Results Screenshots/Capstone 1/` through `Results Screenshots/Capstone 9/`. The companion [HTML index](Results%20Screenshots/evidence.html) links to the grouped files. Numbering runs continuously across the Capstone folders.

| Order | File | What it documents |
| --- | --- | --- |
| 01-05 | Capstone 1: `01-six-swagger-endpoints.png` … `05-pytest-result.png` | Hands-on 1 baseline: six endpoints, registration, one alert after two offline updates, 11 tests passed. |
| 06 | `06-api-endpoints-overview.png` | Collapsed Swagger route groups for devices, alerts, and health. |
| 07 | `07-swagger-api-execution-proof.png` | Expanded Swagger page with captured GET, POST, PATCH, probe, and alerts responses. This is a historical capture from 2026-11-30, before list filters and pagination were added; its “No parameters” label and sample records are not the current API state. |
| 08 | `08-device-list-and-summary.png` | Device inventory and summary endpoint responses. |
| 09 | `09-test-run-26-passed.png` | An earlier 26-test run. |
| 10 | `10-persisted-state-after-restart.png` | Device records returned after restarting the service. |
| 11 | `11-sqlite-persistence-git-commit.png` | SQLite persistence and database ignore-rule commit. |
| 12 | `12-offline-status-update-and-alerts.png` | An online-to-offline update and the resulting alert workflow. |
| 13 | `13-health-response-request-id.png` | Health response carrying its request ID. |
| 14 | `14-patch-trace-events.png` and `14-patch-trace-events.jsonl` | Correlated status-change, alert-created, and request-completed events. |
| 15 | `15-alert-persistence-check.png` and `15-alert-persistence-check.txt` | Alert counts before/after a transition and after a repeated offline update. |
| 16 | `16-alerts-api-response.png` | Persisted alerts returned by `GET /alerts`. |
| 17 | `17-redaction-test-output.png` and `17-redaction-test.jsonl` | Sensitive-field masking in structured logs. |
| 18 | `18-full-pytest-result.png` and `18-full-pytest-result.txt` | Earlier full test result: 32 passed, 1 warning. |
| 19 | `19-final-git-commit.png` and `19-final-git-commit.txt` | The request-tracing implementation commit. |
| 20 | `20-react-dashboard-desktop.png` | Historical Hands-on 5 desktop dashboard (17 devices, 13 online, 4 offline). |
| 21 | `21-react-dashboard-mobile.png` | Historical Hands-on 5 responsive dashboard and scrollable inventory table. |
| 22 | `22-frontend-build.txt` | Earlier Vite production build and lint output. |
| 23-25 | `23-ho5-pytest-result.*`, `24-ho5-seed-runs.*`, `25-ho5-swagger-devices-offline-filter.png` | Hands-on 5 commit in isolation: 38 tests passed; seed inserted 15 then 0; `GET /devices?status=offline` returned 4 offline devices. |
| 26 | `26-react-device-registration-desktop.png` | Hands-on 6 desktop dashboard with the registered Chennai router and 18/14/4 totals. |
| 27 | `27-add-device-form.png` | Add Device form populated with the lab example values, before submission. |
| 28 | `28-search-and-filters.png` | Backend-filtered Chennai router result with online status selected. |
| 29 | `29-react-dashboard-mobile.png` | Hands-on 6 responsive mobile dashboard with registration and filters. |
| 30-36 | `30-ho6-pytest-result.*`, `31-ho6-frontend-build.*`, `32-ho6-swagger-registration-201.png`, `33`–`36` search/status/type/Clear Filters | Hands-on 6 commit in isolation: 38 tests, build and lint passed; Swagger registration 201; each filter and Clear Filters (17/13/4 totals). |
| 37 | `37-hands-on-7-dashboard-desktop.png` | Live analytics dashboard showing device distribution, repeated alerts, latest alerts, and inventory. |
| 38 | `38-hands-on-7-dashboard-mobile.png` | Live responsive Hands-on 7 analytics dashboard on a narrow viewport. |
| 39 | `39-hands-on-7-validation.txt` | Live endpoint totals, idempotent demo seed results, SQLite query plans, backup path, and final validations. |
| 40-43 | `40-ho7-pytest-result.*`, `41-ho7-alert-seed-runs.*`, `42-ho7-frontend-build.*`, `43-ho7-swagger-analytics-devices.png` | Hands-on 7 commit in isolation: 44 tests passed; alert seed inserted 4 then 0 with backups; build and lint passed; Swagger `GET /analytics/devices`. |
| 44-50 | Capstone 8: `44-django-empty-dashboard.png` … `50-django-test-results.png` | Hands-on 8 Django dashboard, inventory, filters, validation, mobile view, and tests. |
| 51-55 | `51-django-admin-index.png` … `55-django-dashboard-after-add.png` | Django Admin with Devices Add/Change, search and filters; Add Device round trip (temporary copy, throwaway superuser). |
| 56-58 | `56-auth-login.png`, `57-auth-admin.png`, `58-auth-viewer.png` | Login and role-specific dashboards using an isolated inventory copy and test accounts. |
| 59-60 | `59-auth-401.png`, `60-auth-validation.txt` | Live anonymous response and Hands-on 9 validation results. |
| 61-63 | `61-ho9-seed-users-and-roles.*`, `62-ho9-api-401-403-checks.*`, `63-ho9-pytest-and-build.*` | User seed 2 then 0 with roles (no hashes); both logins 200, 401/403 checks, admin writes; 51 tests, build and lint passed. |
| 64 | `64-ho9-live-users-and-logins.*` | Live database: 2 active users (admin, viewer) seeded idempotently; both logins 200, 401 without token, viewer write 403; 18 devices and 4 alerts preserved. |
| 65-66 | Capstone 2: `65-ho2-async-probe-demo.*`, `66-ho2-pytest-result.*` | `python -m examples.async_probe_demo`: sequential 0.60 s vs concurrent 0.20 s; Hands-on 2 commit 18 tests passed. |
| 67-71 | Capstone 3: `67-ho3-pytest-and-crud-demo.*` … `71-ho3-devices-after-restart.png` | Hands-on 3 commit with a fresh SQLite file: 26 tests and CRUD demo; /docs; two devices and summary; one offline alert; data after restart. |

The Swagger execution image records an earlier API run; use the current OpenAPI page at `http://127.0.0.1:8001/docs` to inspect the filter and pagination parameters now supported by `GET /devices`.

## Request IDs and Logs

Each HTTP response includes `X-Request-ID`. A caller may provide a 1-64 character value containing only letters, numbers, underscores, or hyphens; otherwise NetPulse generates a UUID hex value. `request_id` correlates events from one HTTP request. `device_id` identifies a persisted device and may appear in multiple requests.

Application events are one JSON object per line. A status transition can produce records like:

```json
{"device_id":"d2b8d6f0-75d8-4dd3-a63b-c5dcd8138dd0","previous_status":"online","status":"offline","event":"device_status_changed","request_id":"lab-trace-401","level":"info","logger":"app.services.device_service","timestamp":"2026-11-30T10:20:50.395978Z"}
{"device_id":"d2b8d6f0-75d8-4dd3-a63b-c5dcd8138dd0","event":"offline_alert_created","request_id":"lab-trace-401","level":"info","logger":"app.services.device_service","timestamp":"2026-11-30T10:20:50.396271Z"}
{"request_id":"lab-trace-401","method":"PATCH","path":"/devices/{device_id}/status","status_code":200,"duration_ms":33.27,"event":"request_completed","level":"info","logger":"app.main","timestamp":"2026-11-30T10:20:50.424962Z"}
```

In this runtime check, device `d2b8d6f0-75d8-4dd3-a63b-c5dcd8138dd0` moved from online to offline under `lab-trace-401`, and the response returned the same request ID. The persisted alert count increased from two to three. Repeating the offline update with `lab-trace-402` left the count at three.

`INFO` records successful registration and status workflows plus every completed request. `WARNING` records handled 404 and 409 domain errors. `ERROR` records unexpected exceptions with their type and traceback; the HTTP error response does not expose exception details.

The redaction processor masks top-level fields named `password`, `token`, `api_key`, `authorization`, or `secret`, regardless of case. This is a last-resort safety net, not permission to log secrets. Do not log whole request bodies, credentials, connection URLs, personal data, or nested sensitive structures.

## ASGI and WSGI

FastAPI and Uvicorn serve the API through ASGI. Uvicorn is the ASGI server; FastAPI is the ASGI application. ASGI supports `async` endpoints such as the simulated probe, so one worker can wait on many I/O operations at once. The older WSGI interface (used by Flask and classic Django deployments) is synchronous: each request occupies a worker until it finishes.

Persistence currently uses synchronous SQLAlchemy sessions and repositories. FastAPI runs synchronous `def` route handlers in its worker thread pool, which keeps blocking database calls off the event loop; avoid adding synchronous database work directly to `async def` handlers. This keeps the current repository and transaction model simple, while an async SQLAlchemy migration may be useful if database concurrency becomes a bottleneck.

## Test

```bash
python -m pytest -q
git diff --check
cd frontend
npm run build
npm run lint
```
