# NetPulse Hands-on 8: Django Fundamentals and Admin

This folder is an independent Django workspace for the NetPulse scenario. Open
`django/` as a separate VS Code workspace. Its `db.sqlite3` and
`.venv/` are local to this project; it does not use the earlier FastAPI/React
application or its database.

The **project** `netpulse_django` supplies settings and top-level routing. The
**app** `devices` contains the device model, Admin registration, views,
templates, static CSS, migrations, tests, and seed command.

## Setup

From this directory, using Python 3.10 or later:

```bash
python -m venv .venv
```

Windows PowerShell:

```powershell
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python manage.py migrate
```

Linux/macOS:

```bash
source .venv/bin/activate
python -m pip install -r requirements.txt
python manage.py migrate
```

This is a local learning configuration with `DEBUG=True` and a non-secret
development-only fallback key. Do not deploy it as-is; production requires
secure settings, a private `DJANGO_SECRET_KEY`, permitted hosts, and a
deployment review. Neither the independent SQLite database nor credentials
should be committed.

## Run and Django Admin

```bash
python manage.py createsuperuser
python manage.py runserver 127.0.0.1:8085
```

Create your own superuser interactively; choose a username and password and
do not share them. The password is not displayed while typing. The Admin login
at <http://127.0.0.1:8085/admin/> then provides Devices Add, Change and
Delete actions, search by device ID/name/IP, and type/status filters. The
dashboard's **Add Device** link uses Django URL reversing to reach the Admin
add form; unauthenticated users are first redirected to login.

Routes:

- `/` — overview with ORM-backed total, online, offline and location counts.
- `/devices/` — inventory, search, type and status filters.
- `/admin/` — Django Admin.

## Migrations and tests

```bash
python manage.py check
python manage.py makemigrations
python manage.py migrate
python manage.py makemigrations --check --dry-run
python manage.py showmigrations devices
python manage.py test
```

Tests use a separate test database and do not alter learner records.

## Seed data

```bash
python manage.py seed_devices
python manage.py seed_devices
```

The command defines 15 devices: five each of Router, Switch and Server,
with 11 Online and four Offline across Chennai, Bengaluru, Hyderabad,
Coimbatore and Mumbai. On a fresh database the output is:

```text
Created: 15; existing: 0; current total: 15.
Created: 0; existing: 15; current total: 15.
```

The command uses `get_or_create(device_id=..., defaults=...)`. Existing IDs
are skipped without overwriting fields; unrelated learner devices are not
removed. When learner records already exist, totals may differ from 15/11/4/5.

## Django ORM and MTV

In `python manage.py shell`:

```python
from devices.models import Device
Device.objects.all()
Device.objects.count()
Device.objects.filter(status="Offline")
Device.objects.filter(device_type="Router")
Device.objects.filter(location="Chennai")
Device.objects.filter(device_name__icontains="Core")
```

`all()` creates a query for all rows, `count()` translates to a SQL count,
and `filter()` adds `WHERE` conditions. `icontains` is a case-insensitive
substring lookup. Querysets are normally evaluated when consumed.

The request flow is **browser → URL route → view → model/ORM → SQLite →
template → browser**. The project route includes the devices app routes; the
view queries the model, passes values to templates, and Django renders HTML.

## Evidence checklist

- [Empty dashboard](../Results%20Screenshots/Capstone%208/44-django-empty-dashboard.png) before seeding.
- [Seeded dashboard](../Results%20Screenshots/Capstone%208/45-django-dashboard-seeded.png) showing 15/11/4/5.
- [Inventory](../Results%20Screenshots/Capstone%208/46-django-inventory.png) and
  [combined search/type/status filter](../Results%20Screenshots/Capstone%208/47-django-search-and-filters.png).
- [Seed, ORM, and test results](../Results%20Screenshots/Capstone%208/48-django-validation.txt).
- [Responsive dashboard](../Results%20Screenshots/Capstone%208/49-django-dashboard-mobile.png) and
  [passing automated test output](../Results%20Screenshots/Capstone%208/50-django-test-results.png).
- [Admin index](../Results%20Screenshots/Capstone%208/51-django-admin-index.png),
  [Admin Devices with search, filters and Add](../Results%20Screenshots/Capstone%208/52-django-admin-device-list.png),
  [Add Device form](../Results%20Screenshots/Capstone%208/53-django-admin-add-device-form.png),
  [device added](../Results%20Screenshots/Capstone%208/54-django-admin-device-added.png) and
  [dashboard after the add](../Results%20Screenshots/Capstone%208/55-django-dashboard-after-add.png).
  These were captured in a temporary copy with a throwaway superuser; the project
  does not create or store a demo superuser.
