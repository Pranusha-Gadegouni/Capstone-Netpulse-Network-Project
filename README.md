NETPULSE NETWORK PROJECT

A small FastAPI modular monolith with route, service, repository, and event responsibilities. Device records and alerts are stored in SQLite at `netpulse.db` and persist across server restarts.

For the independent Hands-on 8 Django implementation, open
[`hands-on-8-django/`](hands-on-8-django/) as a separate workspace and follow
its [setup instructions](hands-on-8-django/README.md). It uses a separate Django
SQLite database and does not integrate with the FastAPI/React application.

## Run NetPulse

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m uvicorn app.main:app --reload
```

API documentation is available at `http://127.0.0.1:8000/docs`.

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

Keep the FastAPI server running at `http://127.0.0.1:8000`, then open a second terminal:

```bash
cd frontend
npm install
npm run build
npm run dev
```

Open the Vite URL shown in the terminal (normally `http://localhost:5173`). The Vite development proxy forwards `/devices` to the FastAPI service.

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

The alert analytics use a `LEFT OUTER JOIN` so devices without alerts remain visible, an `INNER JOIN` plus `GROUP BY`/`HAVING` for repeated-alert devices, and a latest-alert subquery ordered by timestamp and ID. SQLite indexes on `alerts.device_id` and `(timestamp, id)` support these join and latest-event query patterns.

## Evidence Screenshots

The ordered evidence set is in `Results Screenshots/`; its companion HTML index is `Results Screenshots/evidence.html`.

| Order | File | What it documents |
| --- | --- | --- |
| 01 | `01-api-endpoints-overview.png` | Collapsed Swagger route groups for devices, alerts, and health. |
| 02 | `02-swagger-api-execution-proof.png` | Expanded Swagger page with captured GET, POST, PATCH, probe, and alerts responses. This is a historical capture from 2026-11-30, before list filters and pagination were added; its “No parameters” label and sample records are not the current API state. |
| 03 | `03-device-list-and-summary.png` | Device inventory and summary endpoint responses. |
| 04 | `04-offline-status-update-and-alerts.png` | An online-to-offline update and the resulting alert workflow. |
| 05 | `05-persisted-state-after-restart.png` | Device records returned after restarting the service. |
| 06 | `06-test-run-26-passed.png` | An earlier 26-test run. |
| 07 | `07-sqlite-persistence-git-commit.png` | SQLite persistence and database ignore-rule commit. |
| 08 | `08-health-response-request-id.png` | Health response carrying its request ID. |
| 09 | `09-patch-trace-events.png` and `09-patch-trace-events.jsonl` | Correlated status-change, alert-created, and request-completed events. |
| 10 | `10-alert-persistence-check.png` and `10-alert-persistence-check.txt` | Alert counts before/after a transition and after a repeated offline update. |
| 11 | `11-alerts-api-response.png` | Persisted alerts returned by `GET /alerts`. |
| 12 | `12-redaction-test-output.png` and `12-redaction-test.jsonl` | Sensitive-field masking in structured logs. |
| 13 | `13-full-pytest-result.png` and `13-full-pytest-result.txt` | Earlier full test result: 32 passed, 1 warning. |
| 14 | `14-final-git-commit.png` and `14-final-git-commit.txt` | The request-tracing implementation commit. |
| 15 | `15-react-dashboard-desktop.png` | Historical Hands-on 5 desktop dashboard (17 devices, 13 online, 4 offline). |
| 16 | `16-react-dashboard-mobile.png` | Historical Hands-on 5 responsive dashboard and scrollable inventory table. |
| 17 | `17-frontend-build.txt` | Earlier Vite production build and lint output. |
| 18 | `18-react-device-registration-desktop.png` | Hands-on 6 desktop dashboard with the registered Chennai router and 18/14/4 totals. |
| 19 | `19-add-device-form.png` | Add Device form populated with the lab example values, before submission. |
| 20 | `20-search-and-filters.png` | Backend-filtered Chennai router result with online status selected. |
| 21 | `21-react-dashboard-mobile.png` | Hands-on 6 responsive mobile dashboard with registration and filters. |
| 22 | `22-hands-on-7-dashboard-desktop.png` | Live analytics dashboard showing device distribution, repeated alerts, latest alerts, and inventory. |
| 23 | `23-hands-on-7-dashboard-mobile.png` | Live responsive Hands-on 7 analytics dashboard on a narrow viewport. |
| 24 | `24-hands-on-7-validation.txt` | Live endpoint totals, idempotent demo seed results, SQLite query plans, backup path, and final validations. |

The Swagger execution image records an earlier API run; use the current OpenAPI page at `http://127.0.0.1:8000/docs` to inspect the filter and pagination parameters now supported by `GET /devices`.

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

FastAPI and Uvicorn serve the API through ASGI. Persistence currently uses synchronous SQLAlchemy sessions and repositories. FastAPI runs synchronous `def` route handlers in its worker thread pool, which keeps blocking database calls off the event loop; avoid adding synchronous database work directly to `async def` handlers. This keeps the current repository and transaction model simple, while an async SQLAlchemy migration may be useful if database concurrency becomes a bottleneck.

## Test

```bash
python -m pytest -q
```
