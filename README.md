 is showing failed to load page# Device API

A small FastAPI modular monolith with route, service, repository, and event responsibilities. Device records and alerts are stored in SQLite at `netpulse.db` and persist across server restarts.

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
