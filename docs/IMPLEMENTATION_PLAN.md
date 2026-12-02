# ServiceDesk Lite: Assessment and Implementation Plan

Status: **approved 30 Nov 2026. Phases 1–6 complete; feature scope frozen.** No Azure resources have been created, changed or deleted by this work.

## Decision record (30 Nov 2026, supersedes conflicting text below)

| Topic | Decision |
|---|---|
| Base | Step-1 skeleton + port the preview's features and ServiceNow-style UI. Local passwords, *Request an account* and password reset are removed; AD is authoritative. The preview codebase and its SQLite file are kept untouched. |
| Data | Fresh PostgreSQL schema via Alembic; demo data recreated by a seed script (no SQLite import). |
| Region / names | **West US 3**, `sdl-rg-01`, `app-sdl-prod-1`, `psql-sdl-prod-019` (**PostgreSQL 18.6**, Standard_B2ats_v2, 1 GiB), `stsdlprod01`, `kv-sdl-prod-01`. Domain `cryptiq.internal` (NetBIOS `CRYPTIQ`), DC `dc01.cryptiq.internal` / 10.1.1.10. |
| LDAPS | Enterprise Root CA `CRYPTIQ-Root-CA` exists (SHA-256 `9A2CA9AC…92 93`). Connect to `dc01.cryptiq.internal:636`; chain + exact host name enforced. CA from Key Vault secret `ldap-ca-cert`. |
| Revocation | Read-only AD service account + admin-only *Sync from AD*; existing sessions lose access after sync or the revalidation interval. Account creation steps delivered with the sync phase. |
| Key Vault | App Service **Key Vault references** (no Key Vault code in the app). |
| Database TLS | `verify-full` enforced in production, with `DB_SSLROOTCERT=certifi` (see Phase 1 findings). |

## Phase 6 notes

- **Deployment only, no feature changes.** One sequential guide: AZURE_DEPLOYMENT.md (Portal GUI first; commands only for deployment, the database and diagnostics).
- **Deployment method:** `az webapp deploy --type zip` from Azure Cloud Shell, or later from an on-prem PC. It authenticates with Entra ID, so **SCM basic authentication stays disabled**. No publish profiles, no paid services. App Service installs `requirements.txt` (`SCM_DO_BUILD_DURING_DEPLOYMENT=true`).
- **New tooling:** `scripts/make_deploy_zip.py` builds the package (files at the zip root; no `.env`, tests or credentials), with `tests/test_deploy_package.py`.
- **Rehearsal (sandbox only, not Azure):**
  - the package was installed into a fresh Python 3.12 virtual environment and started with the exact startup command in production mode
  - placeholder bootstrap: live 200, ready 503, sign-in page shows only user name and password
  - with PostgreSQL 18 (verify-full) and the stand-in DC over LDAPS, `python -m app.cli check` passed for database, LDAPS and service account (storage needs the Azure managed identity)
  - over HTTPS, all four AD accounts signed in to the right consoles, development sign-in was refused, and the full ticket lifecycle, reports and Sync from AD worked
- **Private access:** private endpoint `pe-sdl-app-01` in `snet-app` + `privatelink.azurewebsites.net`. On-prem resolution uses a `privatelink.azurewebsites.net` zone on DC01 holding the two A records (no resolver, VMs or gateways). Maintenance afterwards is from an on-prem PC over the VPN.

## Phase 5 notes

- **Admin console:**
  - Teams (create, edit, activate or deactivate, members, workload, open tickets)
  - Categories (default group, order, activate or deactivate)
  - SLA policies (P1–P4 targets in hours, active flag, overdue tickets)
  - Role ↔ AD group mapping (the three roles are fixed; only the group changes)
  - Users (search, department filter, profile with teams and tickets)
  - Account history and ticket field-change search, plus the audit log with `admin.*`
  - Reports (`services/reports.py`, plain SQL aggregates and CSS bar charts, CSV export)
  - See ADMIN_GUIDE.md.
- **Migration 0002.** `team_members` gets `is_active`, `removed_at` and `removed_by_id`.
  - Before this, removing a member deleted the row, and the composite FK `(assignment_group_id, assigned_to_id)` then cleared the engineer on **closed** tickets too. History was lost.
  - Now the row is retired and only open tickets are unassigned. New assignments require an *active* membership.
  - An agent can still update an old ticket whose engineer has left, because the engineer is only re-validated when the group or engineer changes. If the requester reopens it, the ticket goes back to the group queue.
- **Deactivation guards.** A group can't be deactivated while it still has unclosed tickets, or while it's the default group of an active category. Inactive categories and groups stay selectable on the tickets that already use them.
- **Audit detail** now keeps one nested level (`{"changes": {"field": [old, new]}}`) with numbers and booleans preserved. Previously, nested values were flattened to text.
- **Simplifications versus the console plan below:**
  - no "app access switch" on users (AD stays the only source)
  - no SLA calendars or business hours
  - no scheduled report emails

## Phase 4 notes

- **Attachments.** The code is in `app/storage.py` (Blob client, managed identity), `app/services/attachments.py` (validation, upload, metadata) and `app/routers/attachments.py` (shared upload handler, download route). Setup and checks: STORAGE_SETUP.md.
- **Simpler than § 7 below.** No `pending` row is written first. The blob is uploaded, then the row is inserted as `active` and committed, and the blob is deleted if the commit fails. A row therefore only ever exists for a stored file. This also suits `sdl_app`, which has no DELETE right on `ticket_attachments`.
- **Orphan check.** `python -m app.cli attachments` replaces the planned `sweep-orphans`. It reports missing blobs and orphaned blobs, and deletes orphans older than an hour only with `--delete-orphans`.
- **No schema change.** The Phase 1 `ticket_attachments` table already had every column.
- **Request size cap.** Multipart requests larger than 5 files × `MAX_UPLOAD_MB` are refused with a friendly 413 before parsing.
- **No new Azure services.** No Functions, Defender for Storage, antivirus, private endpoints or extra accounts. Malware scanning is out of scope (see the known limitations); the type and content checks plus forced-download headers reduce the risk.

## Phase 3 notes

- **Ticket workflow.** The full workflow is in `app/services/tickets.py`. Pages call it, and it writes the ticket changes, history rows and notifications in one transaction.
- **Minimal team membership page.** *Admin → Teams & members* (add or remove IT staff) is included now, because real AD agents must be in a group before they can be assigned. Creating and renaming teams and categories stays in Phase 5. The workflow reads teams, categories and SLA policies from the database, so Phase 5 only adds the management pages.
- **No schema change.** Phase 3 needs no migration; the Phase 1 schema already had every column.
- **Phase 1 review items:**
  - Bootstrap: placeholder `DATABASE_URL` → roles → migrations → Key Vault, without printing the password (DATABASE_SETUP.md § A).
  - Blob Storage uses `ManagedIdentityCredential` in production and `DefaultAzureCredential` locally.
  - `dbsetup` and Alembic refuse anything but verify-full in production.
  - The database owner is checked before roles are created.
  - Readiness is single-flight and cached: one probe at a time, results reused for 5 s.
  - Application Insights covers requests, SQL dependencies, exceptions and logs, with sampling (MONITORING.md).

## Phase 2 notes

- **Sync from AD and revalidation are in Phase 2**, not Phase 5. You asked for revocation of disabled users and revoked roles, so the read-only service account, admin *Sync from AD* and per-session revalidation (`AUTHZ_REVALIDATE_MINUTES`) are implemented now.
- **Read-only ticket views.** The ticket queues and record views are read-only so the consoles and record-level authorization can be shown working. Editing is Phase 3.
- **Revalidation policy if AD is unreachable** (VPN down) while someone is signed in: their session continues until its absolute expiry (8 h), and the next successful check applies any changes. An administrator can still end sessions immediately.
- **No NTLM fallback.** The earlier "NTLM fallback on strongerAuthRequired" idea is deliberately **not** implemented; LDAPS is required and production never falls back.

## Phase 1 findings

1. **`sslrootcert=system` does not work by itself with psycopg-binary.** The bundled OpenSSL's certificate directory is a build-machine path, so connections fail unless `SSL_CERT_FILE` or `SSL_CERT_DIR` is set (tested on PostgreSQL 18). The app uses the pinned `certifi` bundle instead, which contains Azure PostgreSQL's DigiCert Global Root G2 and Microsoft RSA Root CA 2017, and refuses `system` when those variables are missing.
2. **ldap3 does not strictly verify the server name.** It turns off Python's hostname check and accepts a certificate matching the connected host *or* any `valid_names`. The app replaces ldap3's socket wrapping with Python's strict TLS context. Tests prove a wrong CA or wrong host name is rejected.
3. PostgreSQL 15+ semantics are used deliberately:
   - no CREATE on `public` for other roles
   - `ON DELETE SET NULL (assigned_to_id)` on the team-membership foreign key
   - `CREATEROLE` admins (like Azure's `sqladmin`) can create and manage the two app roles

   All of this was verified on PostgreSQL 18.7 as a non-superuser admin.

Inputs: *ServiceDesk Lite – Azure deployment & ITSM functional specification* (29 Nov 2026), the step-1 skeleton (`servicedesk-lite`), and the preview build running on your laptop (`servicedesk-lite-preview`).

---

## 1. What exists today

There are two codebases. Neither one meets the new spec by itself.

| | **Step-1 skeleton** (`servicedesk-lite`) | **Preview build** (`servicedesk-lite-preview`, what you run locally) |
|---|---|---|
| Purpose | Start of the spec-aligned build | Working demo of the ticket flow and UI |
| Size | ~290 lines | ~3,300 lines, 9 passing tests |
| Config names | Match the spec (`DATABASE_URL`, `SESSION_SECRET`, `AUTH_MODE`, `LDAP_*`, `STORAGE_*`) | Different (`SECRET_KEY`, `KEY_VAULT_URL`, `AZURE_STORAGE_ACCOUNT_URL`) |
| Login | Not built (ldap3 installed) | **Local email + password accounts**, self-registration |
| Database | Engine only, no tables | SQLite locally / PostgreSQL, `create_all`, integer IDs, no Alembic |
| Data | None | Demo data in a local SQLite file only |

### Requirement-by-requirement

✅ exists and can be kept · 🟡 partly exists, must change · ❌ missing

| # | Requirement | Status | Notes |
|---|---|---|---|
| 1 | `/portal`, `/agent`, `/admin` interfaces | 🟡 | The preview has one shared UI with role-based menus (`/dashboard`, `/tickets`, `/admin/users`). It needs splitting into three consoles. |
| 1 | Server-side RBAC on every endpoint | 🟡 | The preview checks roles server-side (`require_staff`, `require_admin`, 404 for other people's tickets), but checks are spread across routes. They need one central permission module. |
| 2 | AD login (ldap3) | ❌ | Not built. The preview uses local passwords, which the spec forbids, so they must be removed. |
| 2 | Validated LDAPS, objectGUID identity, group sync | ❌ | |
| 2 | Dev login impossible in production | 🟡 | Step 1 refuses `AUTH_MODE=dev` without `ALLOW_DEV_LOGIN=true`. It must also refuse whenever `ENVIRONMENT=production`. |
| 3 | Alembic migrations, UUID keys | ❌ | Both builds use `create_all`, and the preview uses integer IDs. |
| 3 | Users / tickets / comments / attachments | 🟡 | Exist in the preview with a simpler schema. |
| 3 | Roles, teams, account history, categories, SLA policies, notifications | ❌ | Roles and categories are hard-coded enums in the preview. |
| 3 | Ticket history | 🟡 | The preview's `ticket_events` stores text such as "Open → In Progress", with no field, old/new value or request ID. |
| 3 | Audit logs (auth, admin, config) | ❌ | |
| 4 | Unique ticket numbers | 🟡 | `SDL-00012` is derived from the integer ID. The spec wants a real `INC000001` number. |
| 4 | Assignment group + engineer, membership check | ❌ | The preview has engineer assignment only. |
| 4 | Impact / urgency / priority | 🟡 | Priority only. |
| 4 | Statuses New, Assigned, In Progress, On Hold, Resolved, Closed, Reopened | 🟡 | The preview has 4 statuses and enforced transitions; the transition table needs replacing. |
| 4 | Resolution details | ❌ | |
| 4 | Queues: unassigned, mine, team, all | 🟡 | Unassigned, mine and all exist; team queue is missing. |
| 4 | Concurrent-update protection | ❌ | Two agents saving at once: the last save wins silently. |
| 5 | Public comments vs. internal work notes | ✅ | Built and tested in the preview (employees never receive internal notes). Will be ported. |
| 5 | History with actor, field, old/new, request ID, same transaction | 🟡 | Same transaction ✅. Field-level old/new values and request ID ❌. |
| 6 | Blob Storage with managed identity | ✅ | Both builds use `DefaultAzureCredential`. The preview has a private container, authorized streaming downloads, and type and size limits. |
| 6 | Unique ticket-based blob paths, metadata in DB | ✅ | |
| 6 | Checksum, incomplete-upload cleanup, orphan sweep | ❌ | |
| 7 | Admin: teams, role mapping, categories, SLA, account history, audit history, exports | ❌ | Only a basic user/role page exists, and it is incompatible with AD-managed identity. |
| 7 | Auth success/failure + admin action auditing | ❌ | |
| 7 | Append-only audit with DB permissions | ❌ | |
| 7 | No secrets in logs | 🟡 | Nothing logs secrets today, but there is no redaction safeguard. |
| 8 | Environment-variable config, managed identity | ✅ | Step 1 has it, including startup validation that lists every problem. |
| 8 | PostgreSQL TLS **certificate validation** | ❌ | Step 1 enforces `sslmode=require`, which encrypts but doesn't validate the certificate. The spec wants `verify-full`. |
| 8 | Liveness / readiness endpoints | 🟡 | One `/health` (step 1) that always returns 200 and lists dependency results publicly. It needs splitting, and the public detail must be reduced. |
| 8 | Application Insights via Azure Monitor OpenTelemetry | 🟡 | The preview has it; step 1 doesn't. |
| 8 | Gunicorn/Uvicorn, proxy headers | ✅ | Step 1 (tested with the exact App Service startup command). |
| 9 | Automated tests for the listed areas | 🟡 | The preview has 9 tests covering isolation, notes, transitions, attachment authorization and bulk actions. Missing: team membership, history records, migrations and dependency failures. |
| — | CSRF, security headers, flash messages, friendly errors | ✅ | Preview. Will be ported. |
| — | ServiceNow-style list and record UI | ✅ | Preview. Will be ported onto the three consoles. |

**Conclusion:** most ticketing behaviour and UI exists in the preview, and the correct foundation (config names, startup checks, proxy headers, health) exists in step 1. Identity, schema, teams, history detail, audit, admin and operations are new work.

---

## 2. Decisions (resolved, see decision record above)

**A. Blocking. Please answer these.**

1. **Base and removals.** Proposal: build on the step-1 skeleton and port the preview's working features into it. This **removes** two preview features the spec forbids: local password accounts and self-registration ("Request an account"), and the admin password-reset/role-edit page. All three are replaced by AD.
2. **Existing data.** The only existing records are demo tickets in the preview's local SQLite file, and nothing exists in Azure. Proposal: the first Alembic migration is the baseline on an empty PostgreSQL database, and the demo data is recreated with `python -m app.seed`. There's no import from SQLite, so no real data is lost. From then on, migrations are additive only.
3. **Region, names and domain.** The new spec uses **West US 3**, `sdl-rg-01`, `psql-sdl-prod-01` and **cryptiq.internal**. Earlier documents used UAE North, `SDL-rg-1` and servicedesk.local. The code reads everything from settings, so this only affects the Portal guide. However, App Service VNet integration must be in the **same region as the VNet and VPN gateway**. Which region does your working VPN live in?
4. **LDAPS certificate.** Validated LDAPS needs a certificate on the domain controller. Proposal: install **AD Certificate Services (Enterprise Root CA)** on the DC, which issues the DC certificate automatically. Then export the root CA certificate into Key Vault (secret `ldap-ca-cert`). The app connects to `10.1.1.10:636` and checks that the certificate name is `dc01.cryptiq.internal`, so App Service doesn't need DNS for `cryptiq.internal`. Is this OK, or does the DC already have an LDAPS certificate?
5. **Disabled-account revocation.** AD is checked at every login, and sessions last at most 8 hours. To revoke access sooner, the app needs a **read-only AD service account** (`svc-servicedesk`) for an admin "Sync from AD" button and a sync command. That adds one Key Vault secret (`ldap-bind-password`). Include it, or rely on login-time checks plus an admin "Disable app access" switch?

**B. Defaults I'll use unless you say otherwise.**

| Topic | Proposed default |
|---|---|
| Statuses | New, Assigned, In Progress, On Hold, Resolved, Closed, Reopened. **No separate "Triage" status**; the Unassigned queue is the triage step. |
| Roles | Employee, IT Agent, Application Administrator. The optional **Team Lead role is left out** for now (one more AD group later if wanted). |
| Agent visibility | Agents can open any ticket and use the All Tickets view. This is ServiceNow's default and needed for triage. Employees see only their own tickets. |
| Assignment | Any agent can assign to any team, and to any engineer **who is a member of that team** (enforced in code and by a database foreign key). |
| Priority | Calculated from Impact × Urgency (ServiceNow matrix, §4.3). Employees set urgency; agents can change impact and urgency. |
| SLA | One policy per priority (response and resolution targets), 24×7 clock, due dates calculated on create and when priority changes. No pause during On Hold (later enhancement). |
| Notifications | In-app only (bell icon + list). Email is a later enhancement (it needs an Azure email service). |
| Ticket numbers / blob paths | `INC000001` from a PostgreSQL sequence. Blobs at `tickets/INC000001/{uuid}_{safe_name}`. |
| Upload limits | 5 MB; png, jpg, jpeg, pdf, txt, log. |
| UI | **Bootstrap 5 from CDN** plus one small `app.css`, laid out like the spec's mockups (navy header, left menu). The ServiceNow-style list and record views are ported from the preview. |
| Python / pins | Production stays on **Python 3.12**. Two patch bumps, `psycopg` 3.2.13 and `SQLAlchemy` 2.0.44, also let teammates on Python 3.13/3.14 run it. Tested on all three. |
| Running migrations in Azure | From the App Service **SSH console**, which is inside the VNet and can reach the private database: `alembic upgrade head`. There's no automatic migration on startup. |
| Times | Stored in UTC (`timestamptz`), shown in Asia/Karachi. |

---

## 3. Interfaces and access control

### 3.1 Consoles

| Console | Who | Pages |
|---|---|---|
| `/portal` | Employee (also agents/admins, for their own tickets) | Home, Report an incident, Request a service, My tickets, ticket view (public comments, attachments, confirm/reopen), Notifications, Profile |
| `/agent` | IT Agent, Admin | Unassigned queue, My tickets, My teams' tickets, All tickets, ticket workspace (assign team + engineer, state, impact/urgency, work notes, public replies, resolution), SLA dashboard |
| `/admin` | Application Administrator | Dashboard, Users (AD-linked, read-only identity + app access switch), Roles & AD group mapping, Teams & members, Categories, SLA policies, Account history, Audit logs (search), Reports (CSV export), System health (dependency detail) |
| `/login`, `/logout` | Everyone | AD login; dev login only when allowed (§5.2) |
| `/health/live`, `/health/ready` | Public | Minimal status only (§8) |

After login, users land on the most capable console they're allowed to use.

### 3.2 Permission model

One module, `app/security/permissions.py`, is used by every route:

- `require_role("agent")`: a route dependency that returns **403** and writes an audit `permission_denied` event.
- `can_view_ticket(user, ticket)`, `can_comment(user, ticket, visibility)`, `can_transition(user, ticket, new_status)`, `can_assign(user, ticket, team, engineer)`, `can_upload(user, ticket)`, `can_download(user, attachment)`.
- Ticket queries for employees are always filtered by `requester_id = current user`. A ticket the user may not see returns **404**, so ticket IDs can't be probed.
- Internal work notes are removed **in the query** (`visibility = 'public'` for non-staff), not in the template. No JSON endpoint returns comments without the same filter.

| Action | Employee | Agent | Admin |
|---|---|---|---|
| Create ticket | ✓ | ✓ | ✓ |
| View ticket | own only | all | all |
| Public comment | own tickets | ✓ | ✓ |
| Internal work note (read/write) | ✗ | ✓ | ✓ |
| Assign team / engineer | ✗ | ✓ | ✓ |
| Change status | Resolved → Closed or Reopened on own tickets; cancel own *New* ticket | per §4.2 | per §4.2 |
| Upload attachment | own, not Closed | ✓ | ✓ |
| Admin console | ✗ | ✗ | ✓ |
| Read audit logs | ✗ | ✗ | ✓ (read-only) |

---

## 4. Ticket workflow

### 4.1 Fields

Number, type (Incident / Service request), title, description, category, impact (1–3), urgency (1–3), priority (P1–P4, calculated), status, requester, assignment group, assigned engineer, SLA response and resolution due times, first response time, resolution code and notes, and the timestamps created, updated, assigned, resolved and closed. There's also a reopen count and a **version** used for conflict detection.

### 4.2 Status transitions

| From → To | Who | Rule |
|---|---|---|
| New → Assigned | Agent | Requires team + engineer. Assigning an engineer moves the ticket automatically. |
| New → In Progress | Agent | Assigns to the acting agent if no engineer is set. |
| New → Closed | Requester | Cancel only (resolution code *Cancelled by requester*). |
| Assigned → In Progress / On Hold | Agent | |
| Assigned → New | Agent | Unassign (clears the engineer). |
| In Progress → On Hold | Agent | Reason required (a work note). |
| In Progress → Resolved | Agent | **Resolution code + notes required.** |
| On Hold → In Progress | Agent | |
| Resolved → Closed | Requester (confirms) or Agent | |
| Resolved → Reopened | Requester or Agent | Comment required. Reopen count +1. |
| Closed → Reopened | Agent | Comment required. |
| Reopened → Assigned / In Progress | Agent | |

Anything else is refused server-side with a clear message. The rules live in one table in `services/tickets.py`, which the UI also reads to show only the valid buttons.

### 4.3 Priority matrix (Impact × Urgency)

| | Urgency 1 High | Urgency 2 Medium | Urgency 3 Low |
|---|---|---|---|
| **Impact 1 High** | P1 Critical | P2 High | P3 Moderate |
| **Impact 2 Medium** | P2 High | P3 Moderate | P4 Low |
| **Impact 3 Low** | P3 Moderate | P4 Low | P4 Low |

### 4.4 Concurrent updates

`tickets.version` is an integer incremented on every update. The ticket form posts the version it loaded, and SQLAlchemy's optimistic locking (`version_id_col`) turns a stale save into a conflict. The user sees "This ticket was changed by Fatima Khan at 14:02. Your changes were not saved", with the page reloaded, instead of silently overwriting. Bulk actions apply the same check per ticket.

### 4.5 History in the same transaction

`services/history.py` compares the ticket before and after a change and writes one `ticket_history` row per changed field. Each row holds the actor, field, old value, new value, action, **request ID** and timestamp. It uses the same SQLAlchemy session as the change, so both commit or neither does. Comments, work notes (body not copied into history), attachments and assignments are recorded the same way.

---

## 5. Identity (Active Directory)

### 5.1 Login flow

1. Reject an empty username or password **before** contacting AD.
2. Connect to `LDAP_HOST:LDAP_PORT` with TLS validation:
   - `LDAP_TLS_MODE=ldaps` (port 636) or `starttls` (port 389).
   - The CA comes from `LDAP_CA_CERT` (PEM text, from Key Vault), and the certificate name is checked against `LDAP_TLS_SERVER_NAME` (e.g. `dc01.cryptiq.internal`). Connect and receive timeouts are `LDAP_TIMEOUT`.
   - `LDAP_TLS_MODE=none` is allowed **only** with `ENVIRONMENT=local`.
3. Simple bind as `username@cryptiq.internal` (protected by TLS).
4. Read `objectGUID`, `sAMAccountName`, `userPrincipalName`, `displayName`, `mail`, `department`, `title` and `userAccountControl` (disabled flag). Group membership is resolved **including nested groups** (`LDAP_MATCHING_RULE_IN_CHAIN`).
5. Map roles using the admin-configured AD group names (defaults SDL-Employees / SDL-Agents / SDL-Admins). No matching group or a disabled account means access denied (audited, with a reason category).
6. Upsert the user **by objectGUID**, so a renamed account stays the same user. Write any profile, role or enabled-state differences to `account_history`, then update `last_login_at`.
7. Start the session: user ID + session epoch, a new CSRF token, 8-hour maximum.
8. Audit `login_success`, or `login_failure` with a reason category (bad credentials / not in any group / disabled / directory unavailable), the attempted username and the source IP. **Never** the password.

If AD can't be reached (VPN down), the page says "Login service unavailable – cannot reach company directory" within `LDAP_TIMEOUT` seconds.

### 5.2 Development login

`AUTH_MODE=dev` shows a dropdown of seeded fake users. The app **refuses to start** if dev mode is set with `ENVIRONMENT=production`, or without `ALLOW_DEV_LOGIN=true`. Dev users get synthetic GUIDs and `source='dev'`.

### 5.3 Revocation

Every request reloads the user. If the user is disabled in the app, or their `session_epoch` changed (admin "Sign out everywhere", or role change), the session ends. With decision A5, an admin "Sync from AD" button and `python -m app.cli sync-ad` re-read all known users with the service account, so disabled AD accounts lose access immediately.

---

## 6. Database design

PostgreSQL 18 in Azure (16–18 supported locally). There's no SQLite, because append-only grants, triggers, row versioning and composite foreign keys are PostgreSQL features. All primary keys are `uuid` (generated by the app, `uuid4`), and all timestamps are `timestamptz` in UTC.

### 6.1 Relationship model

```mermaid
erDiagram
    users ||--o{ user_roles : has
    roles ||--o{ user_roles : grants
    users ||--o{ team_members : "member of"
    teams ||--o{ team_members : contains
    categories }o--o| teams : "default group"
    sla_policies ||--o{ tickets : "applies to"
    categories ||--o{ tickets : classifies
    users ||--o{ tickets : "requester"
    teams ||--o{ tickets : "assignment group"
    team_members ||--o{ tickets : "assigned engineer (group+user)"
    tickets ||--o{ ticket_comments : has
    tickets ||--o{ ticket_attachments : has
    tickets ||--o{ ticket_history : records
    users ||--o{ ticket_comments : writes
    users ||--o{ ticket_attachments : uploads
    users ||--o{ ticket_history : "actor"
    users ||--o{ account_history : "subject / actor"
    users ||--o{ audit_logs : "actor (nullable)"
    users ||--o{ notifications : receives
    tickets ||--o{ notifications : about
```

### 6.2 Tables

| Table | Key columns | Constraints and indexes |
|---|---|---|
| `users` | id, **ad_object_guid**, username, upn, email, display_name, department, title, enabled, source (ad/dev), session_epoch, last_login_at, last_synced_at, created_at, updated_at | unique(ad_object_guid), unique(lower(username)), index(email) |
| `roles` | id, code (employee/agent/admin), name, **ad_group_name**, created_at, updated_at | unique(code), unique(ad_group_name) |
| `user_roles` | user_id, role_id, source, granted_at | PK(user_id, role_id); FK users, roles |
| `teams` | id, name, description, is_active, created_at, updated_at | unique(name) |
| `team_members` | team_id, user_id, added_by_id, added_at | PK(team_id, user_id); FK teams, users |
| `categories` | id, name, default_team_id, is_active, sort_order | unique(name); FK teams |
| `sla_policies` | id, priority (1–4), name, response_minutes, resolution_minutes, is_active, updated_at | unique(priority), check(minutes > 0) |
| `tickets` | id, **number**, type, title, description, category_id, impact, urgency, priority, status, requester_id, assignment_group_id, assigned_to_id, sla_policy_id, response_due_at, resolution_due_at, first_response_at, resolution_code, resolution_notes, reopen_count, **version**, created_at, updated_at, assigned_at, resolved_at, closed_at | unique(number) from sequence `ticket_number_seq`; check constraints on impact, urgency, priority and status values; **FK (assignment_group_id, assigned_to_id) → team_members(team_id, user_id) ON DELETE SET NULL (assigned_to_id)**, so the engineer must belong to the group, and removing a member unassigns their tickets instead of blocking. Indexes on status, priority, requester_id, assignment_group_id, assigned_to_id, created_at, updated_at, resolution_due_at; GIN full-text index on title + description (built in, no extension needed). |
| `ticket_comments` | id, ticket_id, author_id, **visibility** (public/internal), body, created_at | FK tickets, users; index(ticket_id, created_at) |
| `ticket_attachments` | id, ticket_id, blob_name, original_filename, content_type, size_bytes, **sha256**, uploaded_by_id, uploaded_at, status (pending/active/deleted), deleted_at, deleted_by_id | unique(blob_name); FK tickets, users; index(ticket_id) |
| `ticket_history` | id, ticket_id, actor_id, action, field, old_value, new_value, **request_id**, created_at | **append-only**; index(ticket_id, created_at) |
| `account_history` | id, user_id, actor_id (null = AD sync/system), source, field, old_value, new_value, request_id, created_at | **append-only**; index(user_id, created_at) |
| `audit_logs` | id, occurred_at, actor_id, actor_username, event_type, outcome (success/failure/denied), target_type, target_id, detail (JSONB, non-secret), source_ip, request_id | **append-only**; index(occurred_at), index(event_type), index(actor_id) |
| `notifications` | id, user_id, ticket_id, event_type, title, body, channel (in_app), status (pending/delivered/read/failed), created_at, read_at | FK users, tickets; index(user_id, status) |

Tickets, comments and history are never hard-deleted. Foreign keys use `RESTRICT` except where stated.

### 6.3 Append-only audit tables

Two layers protect `ticket_history`, `account_history` and `audit_logs`:

1. **Trigger**: an Alembic migration adds a `BEFORE UPDATE OR DELETE` row trigger and a `BEFORE TRUNCATE` trigger that raise an error. This protects even the schema owner from accidental edits.
2. **Grants**: a one-time SQL script, `deploy/db_roles.sql`, creates two login roles. **This runs inside the database; it creates no Azure resource.**
   - `sdl_migrator`: owns the schema and runs Alembic.
   - `sdl_app`: the runtime account. It gets SELECT/INSERT/UPDATE on normal tables and **only SELECT and INSERT** on the three history/audit tables. It has no DELETE, TRUNCATE or DDL anywhere.

Admins can search and export audit records in the UI. There's no edit or delete function.

---

## 7. Attachments

Upload flow:

1. Permission check.
2. Validate the extension and the content (magic-byte sniff for png/jpg/pdf), and enforce the 5 MB cap while streaming.
3. Insert a metadata row with `status=pending`.
4. Upload to `attachments/tickets/INC000123/{uuid}_{safe_name}` with the managed identity.
5. Set `status=active`, write history, then commit.

If the blob upload fails, the row is rolled back. If the database commit fails after upload, the blob is deleted immediately. `python -m app.cli sweep-orphans` also removes blobs with no active row, and `pending` rows, older than one hour (safe to run any time).

> **As built (Phase 4):** no `pending` row: upload first, then commit the `active` row, and delete the blob if the commit fails. The command is `python -m app.cli attachments [--delete-orphans]`. See the Phase 4 notes at the top.

Downloads are streamed through the app after `can_download()`, with `Content-Disposition` and `nosniff` headers. There are no SAS or public URLs, and the container stays private. Storage outages show "Attachments are temporarily unavailable"; the ticket still works.

---

## 8. Operations

- **Request ID**: middleware accepts a safe incoming `X-Request-ID` or creates one. It's stored in a context variable, returned in the response header, written to every history and audit row, and added to logs and telemetry.
- **Logging**: Python `logging` to stdout (App Service Log stream). A redaction filter strips `password`, `token`, `secret`, `cookie`, `authorization` and connection-string patterns. Request bodies are never logged.
- **Telemetry**: `azure-monitor-opentelemetry` starts when `APPLICATIONINSIGHTS_CONNECTION_STRING` is set, and traces requests, SQL, HTTP-to-Blob and exceptions. The portal's codeless Python agent must be **off** to avoid duplicate data (Portal guide covers this).
- **Health**:
  - `/health/live`: 200 if the process runs. No dependency checks.
  - `/health/ready`: 200 if the database answers within 3 s, otherwise **503**. The public body is only `{"status": "ready"}` or `{"status": "not_ready"}`.
  - Full per-dependency detail (database, LDAP TCP/TLS, Blob container) appears only on **Admin → System health**.
  - `/health` stays as an alias of `/health/live`, so existing checks keep working.
- **Database TLS**: production requires `DB_SSLMODE=verify-full` with `DB_SSLROOTCERT=system` (the bundled libpq 17 supports the OS certificate store, which already trusts Azure PostgreSQL's CA). Local defaults to `require`.
- **Failure behaviour**: database errors produce a friendly 503 page and a log entry with the request ID. LDAP timeouts produce the login message. Storage errors are shown as messages. There are no stack traces in responses.

---

## 9. Project structure (target)

```
servicedesk-lite/
├─ app/
│  ├─ main.py               app setup, middleware, routers, error pages
│  ├─ config.py             env settings + startup validation
│  ├─ db.py                 engine (TLS), session, UUID base model
│  ├─ telemetry.py          Azure Monitor OpenTelemetry
│  ├─ logging_config.py     log format + secret redaction
│  ├─ seed.py               python -m app.seed (safe to run twice)
│  ├─ cli.py                sync-ad, sweep-orphans
│  ├─ models/               identity.py, tickets.py, history.py, config.py
│  ├─ auth/                 ldap_client.py, directory_sync.py, dev_login.py
│  ├─ security/             permissions.py, csrf.py, sessions.py, request_id.py
│  ├─ services/             tickets.py (workflow, priority, SLA), assignment.py,
│  │                        history.py, audit.py, notifications.py, attachments.py, reports.py
│  ├─ storage.py            Blob client (managed identity)
│  ├─ routers/              auth.py, portal.py, agent.py, admin.py,
│  │                        attachments.py, notifications.py, health.py
│  ├─ templates/            base.html, _macros.html, auth/, portal/, agent/, admin/, errors/
│  └─ static/               app.css, app.js
├─ migrations/              Alembic env + versions/ (0001_baseline, 0002_append_only, …)
├─ alembic.ini
├─ deploy/db_roles.sql      one-time DB roles + grants (run manually)
├─ docs/                    IMPLEMENTATION_PLAN.md, AZURE_PORTAL_DEPLOYMENT.md, RUNBOOK.md
├─ tests/                   conftest.py (PostgreSQL), test_*.py
├─ requirements.txt         pinned runtime
├─ requirements-dev.txt     pytest, httpx
├─ .env.example
└─ README.md
```

New pinned dependencies: `alembic`, `azure-monitor-opentelemetry`, `tzdata` (Windows timezone data), plus `pytest` and `httpx` (dev only).

---

## 10. Environment variables

| Variable | Required | Local example | Azure value |
|---|---|---|---|
| `ENVIRONMENT` | yes | `local` | `production` |
| `DATABASE_URL` | yes | `postgresql+psycopg://sdl_app:…@localhost:5432/servicedesk` | Key Vault ref → `database-url` (runtime account `sdl_app`) |
| `MIGRATION_DATABASE_URL` | for Alembic only | `…sdl_migrator…` | Not stored in App Service; used in the SSH session only |
| `DB_SSLMODE` | no | `require` (`disable` for a non-TLS local server) | `verify-full` (enforced) |
| `DB_SSLROOTCERT` | no | – | `system` |
| `SESSION_SECRET` | yes | random | Key Vault ref → `session-secret` |
| `SESSION_MAX_HOURS` | no | `8` | `8` |
| `AUTH_MODE` | yes | `dev` | `ldap` |
| `ALLOW_DEV_LOGIN` | no | `true` | `false` (dev mode is refused in production regardless) |
| `LDAP_HOST` / `LDAP_PORT` | yes | `10.1.1.10` / `636` | same |
| `LDAP_TLS_MODE` | yes | `ldaps` or `none` (local only) | `ldaps` |
| `LDAP_TLS_SERVER_NAME` | with TLS | `dc01.cryptiq.internal` | same |
| `LDAP_CA_CERT` | with TLS | PEM text | Key Vault ref → `ldap-ca-cert` |
| `LDAP_DOMAIN` / `LDAP_BASE_DN` | yes | `cryptiq.internal` / `DC=cryptiq,DC=internal` | same |
| `LDAP_TIMEOUT` | no | `5` | `5` |
| `LDAP_BIND_USER` / `LDAP_BIND_PASSWORD` | only with A5 | – | `svc-servicedesk@cryptiq.internal` / Key Vault ref |
| `STORAGE_ACCOUNT_URL` / `STORAGE_CONTAINER` | yes | your storage URL / `attachments` | `https://stsdlprod01.blob.core.windows.net` / `attachments` |
| `MAX_UPLOAD_MB` | no | `5` | `5` |
| `DISPLAY_TZ` | no | `Asia/Karachi` | same |
| `TICKET_PREFIX` | no | `INC` | `INC` |
| `APPLICATIONINSIGHTS_CONNECTION_STRING` | no | – | set by App Insights |
| `LOG_LEVEL` | no | `INFO` | `INFO` |

The app validates all of these at startup and lists every problem.

---

## 11. Migrations

- **Create or upgrade schema:** `alembic upgrade head` using `MIGRATION_DATABASE_URL`.
- **Local first run:**
  1. Install PostgreSQL 16 (Windows installer).
  2. `psql -f deploy/db_roles.sql`
  3. `alembic upgrade head`
  4. `python -m app.seed`
- **Azure first run:**
  1. In the App Service SSH console, which is inside the VNet, run `deploy/db_roles.sql` once with the server admin.
  2. `alembic upgrade head` with the migrator URL.
  3. Optionally `python -m app.seed`.
- **Rules:** additive changes only (new tables, nullable or defaulted columns). Renames and drops happen in two releases, with no downgrade in production. Every migration is tested on a database holding seeded data. CI runs `alembic upgrade head` plus a check that models and migrations match.

---

## 12. Tests

Tests use pytest against a **real PostgreSQL** (`TEST_DATABASE_URL`). Each test run creates the schema with Alembic, so migrations are tested every time. AD is simulated with ldap3's built-in mock server, and Blob Storage with an in-memory fake that has the same interface.

| Area | Tests |
|---|---|
| Employee ticket creation | creates `INC…` number, priority from matrix, SLA due dates, history rows |
| Access isolation | employee can't view, comment on, download from or list another employee's ticket (404), and can't open `/agent` or `/admin` (403 + audit) |
| Agent assignment | assign team + engineer; reassign; history old/new values |
| Team membership validation | engineer not in team → rejected by service **and** by DB foreign key |
| State transitions | every allowed transition; every disallowed one refused; resolution notes required |
| Internal notes isolation | not in employee HTML, notification text or any response; `visibility` can't be forged |
| Audit records | login success/failure, permission denied, role/team/config change → rows; UPDATE/DELETE on audit tables fails |
| Concurrency | two stale saves → second gets a conflict, no lost update |
| Unauthorized operations | CSRF missing, role escalation via form fields, bulk action on hidden tickets |
| Attachments | size/type/content checks; authorized download; orphan cleanup when DB commit fails |
| Migrations | upgrade on empty DB; upgrade on DB with data keeps rows; models match migrations |
| Dependency failures | DB down → 503 page; LDAP timeout → login message within timeout; storage error → message, ticket intact; readiness 503 |
| Dev-login guard | refuses to start with `ENVIRONMENT=production` |

Run:

```
pip install -r requirements-dev.txt
pytest -q
```

with `TEST_DATABASE_URL` pointing at a local PostgreSQL.

---

## 13. Phases

Each phase ends with a working app, passing tests, and exact commands for you to check. I stop after each one.

| Phase | Scope | You can check |
|---|---|---|
| **1 Foundation** | Alembic + PostgreSQL schema baseline (identity, config, history tables), UUID base, DB TLS settings, request ID, log redaction, live/ready health, OpenTelemetry hook, error pages, CSRF, test harness | `alembic upgrade head`, `/health/live`, `/health/ready`, `pytest` |
| **2 Identity & consoles** | LDAP(S) login with objectGUID sync, group → role mapping, dev login guard, sessions + revocation, permission module, `/portal` `/agent` `/admin` shells, login/denied auditing | Dev login as each role; 403s; audit rows |
| **3 Ticketing** | Categories, teams, SLA policies, tickets (numbers, impact/urgency/priority, statuses, assignment group + engineer, resolution, version locking), history, comments/work notes, queues, notifications; portal + agent UI ported from the preview | Full flow: employee raises → agent assigns → resolves → employee closes; history shows every field |
| **4 Attachments** | Blob upload/download with metadata, checksum, validation, cleanup, orphan sweep | Upload/download with `az login`; blocked for other users |
| **5 Administration** | Teams & members, role mapping, categories, SLA config, users & account history, audit search, CSV reports, system health, AD sync (if A5) | Admin changes appear in audit and account history |
| **6 Hardening & docs** | DB roles/grants script, dependency-failure tests, Azure Portal deployment guide, runbook, README | Full test suite; follow the guide |

**Deadline cut line:** phases 1–4 give a complete, demonstrable hybrid ticketing system. Phase 5 is the admin console, and phase 6 makes it production-shaped. If time runs short, phase 5 can ship with teams, categories, SLA and audit search first, with reports and AD sync last.

---

## 14. Azure Portal deployment guide (outline, written in phase 6)

Your spec (§2–§5, §10) already covers creating resources. The guide will add only what this application needs, using your resource names:

1. DC prerequisites: AD CS certificate for LDAPS, export the root CA, firewall TCP 636 from `10.10.3.0/26`, pfSense rule for the App Service subnet.
2. Key Vault secrets: `database-url`, `session-secret`, `ldap-ca-cert` (+ `ldap-bind-password` if A5).
3. App Service settings (table in §10), the startup command, health check path `/health/ready`, and codeless App Insights agent off.
4. Deployment Center (GitHub) or ZIP layout with `app/` at the root.
5. First-run database steps from the SSH console (§11).
6. Verification: ready check, AD login per role, ticket flow, attachment, audit entries, Log stream and App Insights.
7. Troubleshooting table (Key Vault reference red mark, LDAPS certificate errors, private DNS for PostgreSQL and Blob over VPN, 403 from Blob).

---

## 15. Risks

| Risk | Mitigation |
|---|---|
| LDAPS certificate setup on the DC takes time | Planned as the first DC task. Validated StartTLS on 389 is the same-security fallback. |
| Private DB and Blob mean laptops can't reach them | Develop against local PostgreSQL + dev login. Use the SSH console for Azure migrations. |
| Region mismatch between VNet/VPN and App Service | Decision A3 before any Portal work. |
| Private DNS zones vs. on-prem DNS | Only the App Service needs them (Azure DNS). The DC is reached by IP, with name validation via `LDAP_TLS_SERVER_NAME`. |
| Scope vs. deadline | Phase cut line (§13). |
