# Security assessment

Baseline before Hands-on 9: 44 backend tests passed with one Starlette/httpx warning; the frontend production build succeeded. The existing database contained 18 devices and 4 alerts and was backed up before schema changes.

| Area | Baseline assessment | Evidence and limitations |
| --- | --- | --- |
| Authentication | Confirmed issue | Data endpoints were accessible without authentication. |
| Authorization | Confirmed issue | Device registration and status changes had no role checks. |
| Validation | Requires review | Pydantic validates device types, statuses, IPv4 addresses and pagination; further input and error handling need review. |
| SQL queries | Already protected | SQLAlchemy expressions and ORM operations bind input parameters. |
| XSS | Already protected | React renders API data as text; no unsafe HTML rendering was observed. |
| Error handling | Requires review | Unexpected errors return a generic response; validation and authentication errors need review for credential exposure. |
| Secrets | Requires review | No authentication secret existed at baseline; local secret storage and Git exclusion are needed. |
| Logging | Requires review | Structured logging masks known sensitive top-level keys; request bodies must not be logged. |
| CORS | Requires review | No explicit cross-origin policy was configured. |

The probe is simulated and does not change device state.

## Hands-on 9 controls

Authentication uses Argon2 password verification, a dummy hash for unknown users, and signed HS256 tokens with required subject, issued-at and expiry claims. Each request resolves the active user and current role from the database. Deleted or inactive accounts cannot authenticate; SQLite user IDs are not reused. Login errors are generic and validation errors omit submitted values.

| Route | Anonymous | Viewer | Admin |
| --- | --- | --- | --- |
| Health, login, local docs | Allowed | Allowed | Allowed |
| Device, probe, alert and analytics reads | 401 | Allowed | Allowed |
| Device registration and status updates | 401 | 403 | Allowed |
| Profile | 401 | Allowed | Allowed |

Device validation, SQLAlchemy parameterization, React's default text escaping, generic unexpected HTTP errors, security headers and the explicit localhost CORS allowlist remain in place. Passwords and tokens are not deliberately logged; existing structured logging redacts known top-level sensitive fields. Unexpected exception tracebacks are still logged for the existing diagnostics workflow, so deployment logging and possible nested or exception-message secrets require further review.

The signing secret and demo passwords belong in the ignored local `.env`, not in source control. React keeps the token in memory and clears dashboard state on logout or refresh. The local demo does not provide HTTPS, MFA, refresh tokens, token revocation, password reset, or production rate limiting. Production also requires managed secrets and hardened logging.

The screenshots for this lab use a separate SQLite copy and test-only accounts, not the live database. Mobile screenshots of the authenticated dashboard remain pending.

Final validation on 2026-12-04: 51 backend tests passed with the existing Starlette/httpx warning; the frontend build and lint passed. The live database retained 18 devices and 4 alerts; no demo users were seeded there because local demo passwords were not configured. Detailed results are in [60-auth-validation.txt](Results%20Screenshots/Capstone%209/60-auth-validation.txt). Demo passwords were later set locally in the ignored `.env`; the live seed inserted 2 users and then skipped both, both live logins returned 200, and a viewer write returned 403 with 18 devices and 4 alerts preserved ([64-ho9-live-users-and-logins.txt](Results%20Screenshots/Capstone%209/64-ho9-live-users-and-logins.txt)).

An isolated copy of the live database was then verified with locally generated demo passwords: the user seed inserted 2 users and then skipped both; both logins returned 200; missing or invalid tokens returned 401; viewer writes returned 403; admin registration (201) and status update (200) succeeded. See [61-ho9-seed-users-and-roles.txt](Results%20Screenshots/Capstone%209/61-ho9-seed-users-and-roles.txt) and [62-ho9-api-401-403-checks.txt](Results%20Screenshots/Capstone%209/62-ho9-api-401-403-checks.txt).