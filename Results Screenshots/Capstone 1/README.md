# Capstone 1 Evidence

Captured 2026-12-04 by running the Hands-on 1 baseline commit `91c384e` in an isolated temporary copy
(in-memory storage, port 8101). The current project and its SQLite data were not used or changed.

1. `01-six-swagger-endpoints.png` - Swagger shows the six Hands-on 1 endpoints.
2. `02-device-registration-201.png` - POST /devices returns 201 for Branch Router (192.168.10.1).
3. `03-second-offline-patch-200.png` - second PATCH to offline returns 200.
4. `04-exactly-one-offline-alert.png` - GET /alerts returns exactly one alert after two offline updates.
5. `05-pytest-result.png` / `05-pytest-result.txt` - `python -m pytest -q`: 11 passed.

In this baseline the server generates a UUID `device_id`, so the lab's `RTR-101` ID was not sent;
the returned UUID `ab3e51f3-0d4a-4de1-bd17-e704e4a6c349` was used for the PATCH requests.
The 409 re-registration check is covered by the service tests, since IDs cannot repeat via the API.

## Layer responsibilities

- **Route** (`app/routes/`): HTTP only - validates input via Pydantic models, calls the service, maps
  `DeviceAlreadyExistsError`/`DeviceNotFoundError` to 409/404, and declares response models.
- **Service** (`app/services/device_service.py`): business rules - registration, lookups, and detecting the
  online-to-offline transition. No HTTP or storage details.
- **Repository** (`app/repositories/device_repository.py`): storage - an in-memory dict of devices and a list of
  alerts behind `add_device`, `list_devices`, `get_device`, `update_status`, `save_alert`, `list_alerts`.
  A database implementation can later replace it without changing service rules.
- **Event** (`app/events.py`): `create_offline_alert` builds the alert message and UTC timestamp and records it
  through `repository.save_alert()`.

All layers ship as one FastAPI process, making NetPulse a single deployable modular monolith.