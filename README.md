# ServiceDesk Lite

Hybrid-cloud IT service management app: FastAPI on Azure App Service (Linux, Python 3.12), Azure Database for PostgreSQL 18, Azure Blob Storage, and sign-in against on-premises Active Directory (`cryptiq.internal`) over the site-to-site VPN using validated LDAPS.

> **Status: V2 final release (2 Dec 2026). Features frozen.** Upgrade the existing Azure deployment with **[docs/AZURE_DEPLOYMENT.md](docs/AZURE_DEPLOYMENT.md)** (V1 → V2, revision 0002 → 0005). Final test evidence: **[docs/FINAL_REGRESSION_REPORT.md](docs/FINAL_REGRESSION_REPORT.md)**.
> Everything was verified in a **sandbox** (PostgreSQL 16/18, a stand-in Samba DC over LDAPS, Azurite, local stand-ins for the managed-identity and Application Insights endpoints). Live Azure and DC01 behaviour is confirmed only by running the guide's checks.
>
> Guides: **[AZURE_DEPLOYMENT](docs/AZURE_DEPLOYMENT.md)** · [V2_CHANGES](docs/V2_CHANGES.md) · [V2_PLAN](docs/V2_PLAN.md) (requirements → tests) · [FINAL_REGRESSION_REPORT](docs/FINAL_REGRESSION_REPORT.md) · [ADMIN_GUIDE](docs/ADMIN_GUIDE.md) · [DATABASE_SETUP](docs/DATABASE_SETUP.md) · [AD_SERVICE_ACCOUNT](docs/AD_SERVICE_ACCOUNT.md) · [STORAGE_SETUP](docs/STORAGE_SETUP.md) · [MONITORING](docs/MONITORING.md) · [TESTING](docs/TESTING.md)

## V2 at a glance

- **Two web apps, one package:** `app-sdl-prod-1` (`APP_MODE=employee`, public, employees only) and `app-sdl-internal-01` (`APP_MODE=internal`, private endpoint, IT agents and administrators). Each has its own session cookie and secret; the other app's routes don't exist (404). Telemetry role names `sdl-employee` / `sdl-internal`.
- **Exactly one role per user** (SDL-Employees, SDL-Agents or SDL-Admins); several groups = refused and audited. Admins have read-only oversight and configuration rights, never engineer or approval rights.
- **Incidents (`INC`), service requests (`REQ`) and change requests (`CHG`)**, each with its own PostgreSQL sequence. Requester-selected priority (P1–P4) drives the SLA; changes have no SLA.
- **Team-scoped IT work:** agents operate tickets of their active teams, unrouted tickets and tickets assigned to them; tickets they raised are view-and-comment only. Separate **Update** (fields) and **Post** (public comment / internal work note). First response = first public engineer reply.
- **Change management:** form, lifecycle Draft → Awaiting Approval → Approved → Scheduled → Implementing → Review → Closed (+ Rejected, Cancelled), two configured approvers per team, snapshot rounds, rejection with reason, resubmission, invalidation by material edits, audited reassignment, concurrency-safe decisions.
- **Directory synchronization** (internal app): paged, nested discovery of the SDL groups by objectGUID, safe deactivation only after complete scans, conflicts, run history, manual *Sync Now*, automatic runs with a PostgreSQL lock.
- **Minimalist dashboards:** admin (6 KPIs, open/resolved/closed, service health, last sync), IT workspace (4 KPIs, assignments, approvals), employee portal (2 actions, 3 metrics, recent tickets).

## Consoles

| URL | Who (AD group) | What |
|---|---|---|
| `/portal` (employee app, `APP_MODE=employee`) | SDL-Employees only | Separate *Report an incident* (form A) and *Raise a service request* (form B) forms with an explicit priority; track own tickets, public comments, attachments, see resolution, confirm and close, reopen, cancel; notifications; profile from AD |
| `/agent` (internal app, `APP_MODE=internal`) | SDL-Agents only | IT Workspace limited to the agent's teams: Dashboard, My Assignments, My Team Queue, Unassigned Tickets, Incidents, Service Requests, My Raised Tickets, Notifications; Create → New Incident / New Service Request (also on behalf of an employee, with contact channel). Engineer form: **Update** (group, engineer, state, state reason, resolution) and a separate **Post** (public comment or internal work note) |
| `/admin` (internal app) | SDL-Admins only | Dashboard, All Tickets (read-only oversight), Reports (+ CSV export), Users, Teams & members, Categories & Request Types, SLA policies, Roles & AD groups, Audit log, Account history, Ticket field changes, System health ([ADMIN_GUIDE](docs/ADMIN_GUIDE.md)) |

## Ticket workflow

- **Statuses:** New, Assigned, In Progress, On Hold, Resolved, Closed, Reopened. The transitions are exactly the approved table (`app/services/workflow.py`) and are refused otherwise.
- **Requirements on transitions:**
  - Resolving needs a resolution code and notes.
  - On Hold needs a state change reason (IT only, recorded in the history).
  - Reopening needs a reason (requester: a public reason; IT: a state change reason).
- **Automatic changes:**
  - Assigning an engineer moves New/Reopened → Assigned.
  - Unassigning moves Assigned → New.
  - Starting work on an unassigned ticket assigns it to you.
- **Requester actions:** confirm Resolved → Closed, Resolved → Reopened (with a reason), cancel a New ticket.
- **Numbers and priority (V2):** incidents `INC`, service requests `REQ` (changes `CHG`), each from its own PostgreSQL sequence. The requester chooses the priority (P1–P4) directly; SLA response and resolution due dates come from that priority's `sla_policies` row. IT can't change priority. Impact/urgency are kept read-only on legacy tickets only.
- **Routing:** new tickets go to the category's default assignment group. An engineer must belong to the ticket's group: the service checks it and a database foreign key enforces it. Admins manage membership under **Admin → Teams & members**.
- **Conflicts:** every update checks the ticket `version`. A stale form gets a clear "changed by someone else" message, and nothing from it is saved.
- **History:** every field change, comment and work note is written to `ticket_history` (actor, field, old/new value, request ID) **in the same transaction** as the change.
- **Notifications:** in-app notifications are sent to the requester (status changes, replies, resolution, files added by IT) and to the engineer (assignment, requester comments, files added by the requester).

## Administration and reports

- **Configuration without code:** assignment groups (create, rename, activate or deactivate, members), categories (default group, order, activate or deactivate), SLA targets for P1–P4, and the AD group behind each role.
  - Everything is validated and audited with old → new values, and nothing is deleted.
  - Removing an engineer from a group retires the membership (migration 0002), so **closed tickets keep their engineer**; only open tickets go back to the queue.
- **History:**
  - searchable audit log (`admin.*` = every administrative change)
  - searchable account history across all users
  - searchable ticket field-change history
  - all append-only
- **Reports:** totals, open/resolved/closed, overdue, SLA met %, tickets by priority, state, category and group, engineer workload, and the overdue list. Pick 7/30/90 days or all time. Charts are plain HTML/CSS bars, every figure links to the matching list, and CSV export is included. No extra services.
- **Agent lists** gained two filters, *Past resolution SLA* (`sla=overdue`) and *Assigned to* (`assignee=<user name>` / `none`), so dashboard and report figures open the matching tickets.

## Attachments

- **Who can attach:** employees on their own tickets, both when reporting and later; IT agents on tickets in their scope (V2-2) and on changes they manage. Administrators can download but not attach. Nobody can add files once a ticket is **Closed**.
- **Where they're stored:** the files go to the private `attachments` container in `stsdlprod01`, reached with the App Service managed identity (no keys or SAS). The name, size, type, SHA-256, uploader, time and blob path go to PostgreSQL.
- **Panel:** each ticket has a ServiceNow-style **Attachments (n)** panel showing the file name (as a download link), size, uploader and upload time. A paperclip counter sits in the record header, and each upload adds an "Attachment added" entry to the activity stream.
- **Checks:**
  - Up to `MAX_UPLOAD_MB` (default 5) per file and 5 files at a time.
  - Allowed types: PNG, JPG, GIF, PDF, TXT, LOG, CSV, DOCX, XLSX.
  - The content must match the type, and text files must really be text.
  - The browser checks size and type before sending; the server checks everything again.
- **Downloads:** downloads are streamed through the app after the permission check, with `Content-Disposition: attachment`, `nosniff` and `no-store`. Other employees' files return 404, and the attempt is audited.
- **Failures:** a storage outage shows a friendly message and saves nothing; the rest of the ticket keeps working. The blob is uploaded before the metadata row is committed, and is removed again if the commit fails, so there are no broken records.

Details and the production checklist: [docs/STORAGE_SETUP.md](docs/STORAGE_SETUP.md).

Authorization is enforced on the server for every route and record (`app/security/permissions.py`):
- Denied routes return **403** and write a `permission.denied` audit event.
- Other people's tickets return **404**.
- Internal work notes are filtered in the database query, not only in the page template.

## Sign-in

- **Production:** Active Directory only, over **LDAPS** to `dc01.cryptiq.internal:636`. The certificate chain must lead to `CRYPTIQ-Root-CA` (`LDAP_CA_CERT`) and the name must be exactly `LDAP_TLS_SERVER_NAME`.
- **Same connection:** the app checks the verified TLS session *on the same connection, immediately before sending the password*.
- **No fallback:** there's none to plain LDAP, NTLM or development login, and the app refuses to start if production is configured for any of them.
- **Accepted user names:** `ali.khan`, `ali.khan@cryptiq.internal`, `CRYPTIQ\ali.khan`.
- **Not sent to AD:** empty passwords, and user names containing LDAP filter characters.
- **Identity:** users are keyed by **AD objectGUID**. The profile, enabled state and roles are refreshed at every sign-in, and every change goes to `account_history`.
- **Roles:** nested groups count. A user with no SDL group is refused and no account is created.
- **Audit:** `login.success`, and `login.failure` with a reason category (never the password), plus `logout`, `session.revoked`, `permission.denied`, `directory.sync` and `admin.revoke_sessions`.
- **Throttle:** 5 failures per user name, or 20 per IP address, within 5 minutes per worker blocks further attempts without contacting AD.
- **Sessions:** a signed cookie holding only the user ID, a session counter (`session_epoch`) and timestamps. Every request re-reads the user from PostgreSQL:
  - Disabled users and removed roles take effect on the next request.
  - An administrator's *Revoke sessions*, or a role removed by AD sync, increases the user's session counter, which ends all their sessions.
  - With the service account configured, signed-in AD users are re-checked every `AUTHZ_REVALIDATE_MINUTES`.
  - Sessions end after `SESSION_MAX_HOURS` regardless.
- **Development login** (a dropdown of `dev-*` users from `python -m app.seed`) needs `ENVIRONMENT=local` + `AUTH_MODE=dev` + `ALLOW_DEV_LOGIN=true`. It's impossible in production, and existing dev sessions end once it's turned off.

## Project layout

```
app/
  main.py            app setup, middleware, routers
  config.py          settings from environment variables, validated at startup
  pem.py             CA certificate parsing (Key Vault / .env formats)
  db.py              engine (TLS, small pool), sessions, declarative base (schema "sdl")
  dbsetup.py         create-roles / migrate / database-url commands
  cli.py             `python -m app.cli check` diagnostics
  errors.py          friendly 4xx/5xx pages, no stack traces
  logging_config.py  log format with request ID + secret redaction
  telemetry.py       Azure Monitor OpenTelemetry (Application Insights)
  templating.py      Jinja2 + Asia/Karachi time display
  storage.py         Blob container client (managed identity / az login)
  seed.py            python -m app.seed: development users + demo tickets (refused in production)
  auth/              ldap_tls.py (strict LDAPS), directory.py (AD client), identity.py (objectGUID upsert,
                     roles, account history), login.py, sync.py (directory synchronization), sync_scheduler.py (automatic sync, internal app)
  security/          permissions.py (central RBAC), session.py (revocation), throttle.py,
                     request IDs, CSRF, security headers
  services/          workflow.py (lifecycle + priority matrix), audit.py, diagnostics.py
  models/            identity, catalog, tickets, history (append-only)
  routers/           health, auth, portal, agent, admin
  templates/         console.html (banner + navigator), portal/, agent/, admin/, ticket_detail.html
  templates/, static/
migrations/          Alembic (0001 baseline: schema, sequence, triggers, grants, reference data)
deploy/db_roles.sql  psql alternative to `dbsetup create-roles`
docs/                IMPLEMENTATION_PLAN.md, DATABASE_SETUP.md, AD_SERVICE_ACCOUNT.md, TESTING.md
scripts/dev/         samba_test_dc.sh (stand-in AD DC for tests only)
tests/               pytest suite (needs PostgreSQL)
```

## Run locally

Requirements: Python 3.12 and PostgreSQL 16–18 (local install). Docker is not needed.

```powershell
py -3.12 -m venv .venv
.venv\Scripts\python -m pip install -r requirements-dev.txt
copy .env.example .env      # then edit .env
```

Create the database, roles and schema as described in [docs/DATABASE_SETUP.md § C](docs/DATABASE_SETUP.md#c-local-postgresql-development-and-tests), then:

```powershell
.venv\Scripts\python -m app.cli check
.venv\Scripts\python -m uvicorn app.main:app --reload
```

For local work without AD, use development sign-in: in `.env` set `AUTH_MODE=dev` and `ALLOW_DEV_LOGIN=true`, then run `python -m app.seed`. Open http://127.0.0.1:8000 and pick *Ali Khan* (employee), *Bilal IT* (agent) or *Admin IT* (administrator).

## Configuration

Every setting is an environment variable: App Service *Environment variables* in Azure, `.env` locally. The app checks them all at startup and lists every problem before exiting.

| Variable | Required | Local | Azure |
|---|---|---|---|
| `ENVIRONMENT` | yes | `local` | `production` |
| `APP_MODE` | yes in production | `internal` (default) or `employee` | `employee` on `app-sdl-prod-1`, `internal` on the private IT/admin app (V2) |
| `DATABASE_URL` | yes | `postgresql+psycopg://sdl_app:…@localhost:5432/servicedesk` | Key Vault reference → `database-url` |
| `DB_SSLMODE` | no | `disable` or `require` | `verify-full` (**enforced** in production) |
| `DB_SSLROOTCERT` | no | – | `certifi` (default) |
| `DB_POOL_SIZE` / `DB_MAX_OVERFLOW` | no | `2` / `1` | `2` / `1` (both apps; see docs/V2_CHANGES.md) |
| `SESSION_SECRET` | yes | any long string | Key Vault reference → `session-secret` (≥ 32 chars enforced) |
| `SESSION_MAX_HOURS` | no | `8` | `8` |
| `AUTHZ_REVALIDATE_MINUTES` | no | `15` | `15` |
| `AUTH_MODE` | yes | `dev` | `ldap` (dev is **refused** in production) |
| `ALLOW_DEV_LOGIN` | no | `true` | `false` (`true` is **refused** in production) |
| `LDAP_HOST` | yes | `dc01.cryptiq.internal` | `dc01.cryptiq.internal` |
| `LDAP_PORT` | no | `636` | `636` |
| `LDAP_TLS_MODE` | no | `ldaps` (`none` allowed locally only) | `ldaps` |
| `LDAP_TLS_SERVER_NAME` | no | defaults to `LDAP_HOST` | – |
| `LDAP_CA_CERT` | with TLS | PEM text in quotes | Key Vault reference → `ldap-ca-cert` |
| `LDAP_DOMAIN` / `LDAP_BASE_DN` | yes | `cryptiq.internal` / `DC=cryptiq,DC=internal` | same |
| `LDAP_TIMEOUT` | no | `5` | `5` |
| `LDAP_NETBIOS_DOMAIN` | no | `CRYPTIQ` (derived) | `CRYPTIQ` |
| `LDAP_BIND_USER` / `LDAP_BIND_PASSWORD` | for directory synchronization and revalidation | `svc-servicedesk@cryptiq.internal` / … | `svc-servicedesk@cryptiq.internal` / Key Vault reference → `ldap-bind-password` |
| `LDAP_PAGE_SIZE` | no | `500` (max 1000, AD MaxPageSize) | `500` |
| `DIRECTORY_SYNC_SCHEDULER` | no | `on` (only the internal app ever schedules; `off` disables it there) | `on` on `app-sdl-internal-01` |
| `DIRECTORY_SYNC_CHECK_SECONDS` | no | `60` (how often each worker checks whether a sync is due; the interval itself is set in the app) | `60` |
| `STORAGE_ACCOUNT_URL` / `STORAGE_CONTAINER` | yes | `https://stsdlprod01.blob.core.windows.net` / `attachments` | same |
| `MAX_UPLOAD_MB` | no | `5` | `5` (per file; up to 5 files per upload) |
| `DISPLAY_TZ` / `TICKET_PREFIX` | no | `Asia/Karachi` / `INC` | same |
| `APPLICATIONINSIGHTS_CONNECTION_STRING` | no | – | set by Application Insights |
| `LOG_LEVEL` | no | `INFO` | `INFO` |

**Secrets** use **App Service Key Vault references**: App Service reads the secret with its managed identity and passes it to the app as an ordinary environment variable. For example:

```
@Microsoft.KeyVault(SecretUri=https://kv-sdl-prod-01.vault.azure.net/secrets/ldap-ca-cert/)
```

The app holds no Key Vault code and no secrets. The multi-line `ldap-ca-cert` value is accepted with real newlines, CRLF, literal `\n`, or flattened onto one line. It's re-encoded and loaded into the LDAPS TLS context, and the app won't start if it isn't a valid certificate.

## Diagnostics (safe in the App Service SSH console)

```bash
python -m app.cli check              # everything
python -m app.cli check database     # TLS (verify-full), migration revision, sdl_app permissions
python -m app.cli check ldap         # LDAPS handshake: CRYPTIQ-Root-CA chain + dc01.cryptiq.internal name
python -m app.cli check directory    # service account bind over LDAPS + the SDL groups exist
python -m app.cli check storage      # Blob write/read/delete via managed identity + container is private
python -m app.cli attachments        # attachment rows vs blobs (missing blobs, orphaned blobs)
python -m app.dbsetup migrate --host <server>   # apply new migrations once (V2: 0003-0005)
python -m app.cli check-login ali.khan   # real AD sign-in test (password prompt); read-only, no session
```

No secrets are printed. Administrators see the same checks under **Admin → System health**.

## Key Vault secrets

| Secret | App setting | Status |
|---|---|---|
| `session-secret` | `SESSION_SECRET` | exists |
| `ldap-ca-cert` | `LDAP_CA_CERT` | exists |
| `database-url` | `DATABASE_URL` | create in AZURE_DEPLOYMENT.md Step 14 |
| `ldap-bind-password` | `LDAP_BIND_PASSWORD` | create in AZURE_DEPLOYMENT.md Step 3 |

## Health endpoints

| Path | Meaning |
|---|---|
| `/health/live` | The process is running (200). Use for liveness. |
| `/health/ready` | The database answered within 3 s (200), otherwise **503**. Use as the App Service health check path. |
| `/health` | Alias of `/health/live`. |

Responses contain only `{"status": ...}`: no hosts, versions or errors.

## Tests

See [docs/TESTING.md](docs/TESTING.md). It separates the **simulated AD** tests (stand-in Samba AD DC) from the **real DC01** checks you run at integration time. The tests need a PostgreSQL server and an account that can create databases and roles. The suite creates its own throwaway database each run, applies `db_roles` and the migrations exactly as in production, and drops the database afterwards.

```powershell
$env:TEST_ADMIN_DATABASE_URL = "postgresql+psycopg://postgres:<password>@localhost:5432/postgres"
.venv\Scripts\python -m pytest -q
```

They cover:
- configuration guards (dev login and weak TLS refused in production; CA certificate formats)
- migrations (full schema, models match migrations, re-running preserves data, no downgrade)
- database permissions (`sdl_app` can't delete records, rewrite history or change the schema; the owner can't rewrite history either)
- ticket constraints (engineer must belong to the team, value checks, unique numbers, concurrent-edit detection)
- LDAPS validation against a fake DC (wrong CA or wrong host name rejected)
- health, error pages, request IDs, security headers, CSRF, database outage, log redaction
- V2: both app modes, sessions (per site, concurrent, multi-device), forms, numbering, team scope, directory sync (stand-in DC), change management and approvals, dashboards, the full 0002 → 0005 migration path

## Azure App Service

Upgrade with **[docs/AZURE_DEPLOYMENT.md](docs/AZURE_DEPLOYMENT.md)**: pre-checks, preserving V1, the write freeze, the one-time migration 0002 → 0005 as `sdl_migrator` from the internal app's SSH console, Entra ID–based `az webapp deploy` to both apps (SCM basic auth stays disabled; the internal app only from the VPN), the app settings of both apps, directory sync rollout (scheduler off first), teams and approvers, acceptance checklist and recovery. Build the package with `python scripts/make_deploy_zip.py` → `dist/servicedesk-lite-v2-deploy.zip` (files at the ZIP root; the same file for both apps).

Startup command:

```
gunicorn -w 2 -k uvicorn.workers.UvicornWorker app.main:app --bind=0.0.0.0:8000 --timeout 120 --forwarded-allow-ips="*"
```

**Demo data:** in Azure the migrations create the reference data (roles and AD group mapping, SLA policies, 3 assignment groups, 7 incident categories, 5 request types). The demo seed (`python -m app.seed`) is for local development only and refuses to run in production. Users appear through directory synchronization (or at their first AD sign-in); tickets are the ones you create.
