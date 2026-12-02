# ServiceDesk Lite V2: changelog and upgrade notes

The plan and the requirements-to-tests mapping are in [V2_PLAN.md](V2_PLAN.md). This file records what each V2 phase actually changed.

**Evidence labels:**
- **Sandbox:** automated tests plus a local run, using PostgreSQL 18, the stand-in Samba DC and Azurite.
- **Live:** your Azure resources. Nothing here is live evidence; no V2 phase has been deployed.

---

## V2-1: Role and mode isolation (2 Dec 2026)

### What changed

| Area | Change |
|---|---|
| **Two web apps, one package** | New setting **`APP_MODE`**:<br>• `employee` (public app, `/portal` only)<br>• `internal` (private IT/admin app, `/agent` for agents and `/admin` for admins)<br>The other mode's routes aren't mounted, so they return **404**. Shared on both: `/login`, `/logout`, `/attachments/{id}`, `/health*`, `/robots.txt`. `app.main:app` is unchanged for Gunicorn; `create_app(mode)` builds either app |
| **Start-up check** | With `ENVIRONMENT=production`, a missing or unknown `APP_MODE` stops the app with a clear message. Locally it defaults to `internal` |
| **Exactly one role** | `Principal` now has exactly one role. **No inheritance:** an admin is not an agent, and an agent or admin has no employee portal |
| **Role conflict** | A user mapped to **several** SDL groups is **refused** at sign-in (HTTP 403, *"Your account is in more than one ServiceDesk Lite group…"*), audited as `login.failure`/`denied` with reason `role_conflict` and the roles. Any open session ends on its next request (`session.revoked`, `role_conflict`). Access returns automatically once AD is corrected |
| **Wrong site** | A correct password for a role not allowed on this site → **403**, **no authenticated session**, audited as `login.failure`/`denied`, reason `wrong_site` (with role and site). The message points to the other site. A role change while signed in (for example an employee becoming an agent) ends the session on the next request (`session.revoked`, `wrong_site`) |
| **Admins** | **Read-only oversight:** new `/admin/tickets` (all tickets: search, filters, sort) and `/admin/tickets/{number}` (fields, activity including work notes, attachment downloads, **no forms**).<br>Every `/agent` route and action returns **403** for admins. Admin dashboard, reports, users, teams, categories and SLA links now open the read-only list instead of the agent workspace.<br>Admins **can't be team members, engineers or (later) approvers**. Existing memberships stay in the history but no longer count |
| **Agents** | No portal or console switcher. *Notifications* moved into the workspace (`/agent/notifications`). The *New* and *Raise a ticket* links into the portal are gone; creating INC, REQ and CHG inside the workspace arrives in V2-2 and V2-4 |
| **Teams and engineers** | Only users whose single role is **IT Agent** can join a team or be assigned tickets ("Only enabled IT agents (SDL-Agents) can join assignment groups. Administrators oversee teams but are not team members.") |
| **Sessions** | Separate cookie per app: `sdl_session` (employee) and `sdl_internal` (internal). Host-only (no `Domain`), `HttpOnly`, `SameSite=Lax`, `Secure` in production. Each app has its **own `SESSION_SECRET`**, so a cookie from one app is worthless on the other. CSRF, logout, absolute expiry (8 h) and AD revalidation (15 minutes) are unchanged |
| **Headers** | Every response carries `X-Robots-Tag: noindex, nofollow`, and `/robots.txt` disallows everything. This is a courtesy, not a security control |
| **Forwarded headers** | `X-Forwarded-For` is used only for audit addresses and sign-in throttling, **never for authorisation**. The private app's network boundary is enforced by Azure (private endpoint, public access disabled) |
| **Telemetry** | Same Application Insights connection string. `cloud_RoleName` is **`sdl-employee`** or **`sdl-internal`** (via `OTEL_SERVICE_NAME`), so the two apps can be told apart |
| **UI** | The console switcher is removed. The banner shows *Self-Service* or *Internal*. The sign-in page names the site (*Employee Self-Service* / *IT Service Desk (internal)*). Development sign-in (local only) lists only the users of that site. Admin navigation: Dashboard, All Tickets (read-only), Users, Teams & Members, Categories, SLA Policies, AD Role Mappings, Audit & Account History, Reports & Health. *Directory Synchronization* and *Change Approval Owners* arrive in V2-3 and V2-4 |
| **Demo seed (local only)** | `dev-admin.it` is no longer a team member, and the seed ticket it used to be assigned goes to `dev-bilal.it` |

**No database migration** in V2-1. The schema stays at `0002`.

### Database connection budget (sdl_app CONNECTION LIMIT 15)

| Consumer | Connections (worst case) |
|---|---|
| Employee app: 2 Gunicorn workers × (`DB_POOL_SIZE` 2 + `DB_MAX_OVERFLOW` 1) | 6 |
| Internal app: 2 workers × (2 + 1) | 6 |
| Readiness probe (`/health/ready`) | **0 extra**: it borrows a pooled connection, and when all are busy it doesn't probe (keeps the last result). Before V2 it opened its own connection, which would have made the worst case 16 |
| Background tasks | **None in V2-1.** V2-3's automatic directory sync will run inside the internal app's workers, holding one *pooled* connection for its PostgreSQL advisory lock. 0 extra; this table will be re-checked in V2-3 |
| SSH diagnostics (`python -m app.cli check`, `attachments`) | 1 (one connection at a time, separate process) |
| **Total `sdl_app`** | **13 ≤ 15** |
| Migrations, `dbsetup` | Use `sdl_migrator` / the server admin, not `sdl_app` (not counted) |

`DB_POOL_SIZE=2` and `DB_MAX_OVERFLOW=1` are now the **code defaults** too, so the budget holds even if the settings are forgotten. Set them explicitly on both apps anyway. Tested by `test_app_mode.py::test_readiness_probe_never_opens_an_extra_connection`.

### Upgrade notes (for when you deploy, in V2-5; not now)

- **New app setting on `app-sdl-prod-1`:**
  - `APP_MODE=employee`; without it the app refuses to start in production.
  - Also `DB_POOL_SIZE=2` and `DB_MAX_OVERFLOW=1`.
- **The internal app** (`app-sdl-internal-01`, V2-5) gets:
  - `APP_MODE=internal`
  - its **own** `SESSION_SECRET`: a new Key Vault secret, for example `session-secret-internal`
  - the same shared integration settings as the employee app
- **Before upgrading, check AD:**
  - Nobody may be in more than one of SDL-Employees, SDL-Agents and SDL-Admins; such accounts are refused until fixed.
  - `admin.it` will no longer have the agent workspace. Agents and admins sign in **only** on the internal app; employees only on the public app.
- **Existing records:** none are changed.
  - Tickets assigned to an admin keep that assignment, and an agent can reassign them.
  - Admin team memberships remain in the history but are ignored for assignment.

### Tests

| | Result |
|---|---|
| Full suite, PostgreSQL 18 (verify-full), stand-in DC, Azurite | **266 passed** (238 at the end of V1 + 28 new). V1 tests that expected admin inheritance or a single shared app were rewritten to V2 rules (listed below) |
| Same, reversed file order | 266 passed |
| PostgreSQL 16 (TLS `require`) | 263 passed, 3 skipped (production-mode tests need verify-full) |
| Azurite stopped | 258 passed, 8 skipped (the Azurite tests) |
| Screenshots (`v2-1-screenshots/`) | Local run of **one package as two apps**:<br>• AUTH_MODE=ldap against the stand-in DC over LDAPS for the sign-in, refusal and conflict screens<br>• development sign-in for the rest<br>Sandbox only |

**New tests:**
- **`test_app_mode.py` (11):** `APP_MODE` validation, `create_app` guard, noindex header and robots.txt, forged forwarded headers, telemetry role name per app, readiness probe within the pool.
- **`test_rbac.py` (rewritten, 27):**
  - each site mounts only its own consoles
  - other site's routes → 404
  - **anonymous route matrix over every registered route of both apps**
  - **signed-in matrix: agent refused every `/admin` route, admin refused every `/agent` route (GET and POST)**
  - admin read-only oversight; dev sign-in per site; wrong-site refusal without a session
  - two roles = conflict; no console switcher
- **`test_sessions.py` (+4):** cookie name and flags per site; a cookie is useless on the other site; `Secure` in production.
- **`test_ad_auth.py` (+4, stand-in DC):** wrong site for an employee, agent and admin → 403 with no session and an audit row; a real AD user in two SDL groups is refused and their open session revoked.

**Rewritten V1 tests (rules changed, nothing deleted):**
- `test_admin_has_all_consoles` → `test_admin_is_not_an_agent` + `test_admin_has_read_only_oversight_of_tickets`
- employee access to `/agent` and `/admin` now expects 404 (not mounted) instead of 403
- `test_concurrent_agent_edits…` uses two tabs of the same agent (admins can't edit)
- `test_only_staff_can_join_teams` also checks that an admin can't join
- admin report and history tests follow links into `/admin/tickets`
- the role-revocation session test expects the session to end (`wrong_site`)

---

## V2-2: Incidents, service requests and IT communication (2 Dec 2026)

Status: **implemented in the sandbox, awaiting your review.** Nothing deployed; the live database is untouched.

### What changed

| Area | Change |
|---|---|
| **Numbering** | Three independent PostgreSQL sequences: incidents `INC` (`ticket_number_seq`, as before), service requests **`REQ`** (`req_number_seq`), changes **`CHG`** (`chg_number_seq`, reserved for V2-4). The format is the prefix plus at least six digits. `nextval` is atomic, and both web apps use the same database, so numbers are unique across both deployments. A rolled-back transaction may leave a **gap**; a number is **never reused**. No gapless mechanism, as agreed |
| **Form A: employee incident** | *Report an incident*: requester and department (read-only), **category** (incident categories only), **priority** (`-- Select priority --` P1–P4, mandatory, no default), short description, description, attachments. The service-level target for the chosen priority is shown as a hint. **No impact or urgency** |
| **Form B: employee service request** | *Raise a service request*: requester and department, **request type** (request types only), **priority**, requested item or service, optional **required-by date** (not in the past, at most one year ahead), business justification, attachments. New tickets get a `REQ` number |
| **Priority and SLA** | The requester chooses P1–P4 directly. The SLA (respond by / resolve by) comes from the SLA policy of that priority. Impact and urgency are no longer collected; forged values are ignored. **Engineers can't change priority, category, title or description** (read-only on the engineer form, ignored by the server) |
| **Form C: IT creation** | *Create → New Incident / New Service Request* in the IT workspace. *Requested for*: yourself or any enabled user whose only role is employee (not other agents, not admins). **Contact channel** is mandatory: portal, telephone, email or walk-in. Optional first assignment: group and engineer, where the engineer must be a member of the group. The ticket records **`requester`** and **`created by`** separately; the history says *"logged by Bilal IT for Ali Khan via Telephone"*. The employee sees the ticket in their portal and gets a *received* notification. Employees never see form C (404), and admins get 403 |
| **Form D: Update (fields only)** | The engineer form saves **only** assignment group, assigned to, state, **state change reason** and resolution code/notes (a server-side allowlist). A state change reason is **required for On Hold and for reopening**. It's recorded as a `state_reason` history row, visible to IT and **not** on the portal. Update never creates a comment, even if message fields are forged into the request |
| **Form E: Post (message only)** | A separate *Communication* panel with its own **Post** button and a choice of public comment (the requester sees it) or internal work note (IT only). Posting never changes assignment, state or any other field, and doesn't bump the ticket version, so an open Update form in another tab stays valid. Public engineer posts count as the first response and notify the requester; requester posts notify the engineer; **internal notes notify nobody** |
| **Team scope (C1)** | An agent may **operate** a ticket (open the engineer view, update, post, upload) when: it's assigned to them, **or** its group is one of their *active* teams, **or** it has no group yet (the unrouted triage pool). Everything else returns **404** for that agent: queues, dashboard figures, **search**, direct URLs, Update/Post/upload endpoints and **attachment downloads**. A transfer to another group clears the engineer (if not a member) and moves operational access to the new team; the old engineer is redirected to their team queue with *"…is now with Systems & Applications; it has left your queues."* |
| **Requester capacity (C1)** | An agent who **raised** a ticket, or logged it on behalf of someone, and has no engineer scope on it, sees it under **My Raised Tickets** (`/agent/raised/{number}`) in requester view: fields, public comments, attachments, public comment box. **No internal notes, no operational fields.** Opening `/agent/tickets/{number}` redirects there. Only the **requester** can confirm or reopen, not an IT creator acting on someone's behalf. If the agent also has engineer scope, the requester view links to the engineer view |
| **IT navigation** | *IT Workspace*: Dashboard, My Assignments, My Team Queue, Unassigned Tickets, Incidents, Service Requests, My Raised Tickets, Notifications. *Create*: New Incident, New Service Request. Every list is limited to the agent's scope; *All Tickets in My Scope* replaces *All tickets* |
| **Request types (D3)** | `categories.kind` is `incident` or `request`. Admin *Categories & Request Types* has a Kind column and kind selection. Names are unique **per kind**, so *Other* can exist in both lists. Seeded request types: Software license (Systems & Applications), Application access (Service Desk), Equipment (Service Desk), Shared folder (Systems & Applications), Other (Service Desk). Each form offers only its own kind, and a wrong kind is refused |
| **Legacy records** | Existing tickets keep their numbers, including **INC-numbered service requests**, and they appear in the Service Requests queue. They also keep their impact and urgency, shown read-only to IT as *Legacy impact / urgency*. New tickets store impact/urgency as empty. Existing tickets get `created_by` = requester and channel = portal |
| **Small fixes** | The resolved-ticket hint (*"click Confirm fixed & close"*) now shows only to the person who can confirm. An IT creator sees *"Ali Khan confirms the fix or reopens it"*. History in the attachment test is ordered explicitly. Unused imports removed |
| **Demo seed (local only)** | Two more agents for scope testing: `dev-hina.it` (Systems & Applications) and `dev-usman.it` (Network Operations and Service Desk) |

### Migration 0003 (`0003_v2_tickets_and_requests`)

Additive and **forward-only**: `downgrade` refuses; restore from a backup instead. Runs as `sdl_migrator` in one transaction:

1. `ticket_number_seq` is set to at least the highest existing `INC` number, so new incidents continue above legacy ones.
2. `req_number_seq` and `chg_number_seq` are created, started above any existing `REQ`/`CHG` number, and `USAGE, SELECT` is granted to the app role.
3. `tickets.created_by_id` is added, back-filled from `requester_id`, then made `NOT NULL`, with a foreign key to `users` and index `ix_tickets_created_by_id`.
4. `tickets.contact_channel` is added (default `portal`, check constraint `ck_tickets_contact_channel`), along with `tickets.required_by` (date, nullable).
5. `tickets.impact` and `tickets.urgency` become **nullable** with no default. Existing values are kept.
6. `categories.kind` is added (default `incident`, check constraint `ck_categories_kind`). `uq_categories_name` is replaced by `uq_categories_kind_name (kind, name)`.
7. The five request types are inserted if missing.

Existing rows are **not rewritten**, apart from the two new columns being filled in. The append-only history and audit triggers are unchanged.

**Tested on a populated 0002 database** (`test_migrations.py::test_0003_preserves_a_populated_0002_database`, scratch database):
- Contents: users, team memberships, tickets (including a legacy INC-numbered service request with impact/urgency), public comments and work notes, attachment metadata, and ticket history.
- Every pre-existing row is compared before and after the upgrade. Tickets, comments, attachments, history, users and memberships are identical apart from the two new filled-in columns.
- Each new sequence starts above the existing numbers, and `sdl_app` can use all three sequences (INC continues at 13 after legacy INC000012).
- `sdl_app` still can't update or delete history.

The sandbox **demo** database (local container, not Azure) was also upgraded 0002 → 0003. Its 30 tickets, 24 comments, 115 history rows, 10 attachments and 8 users were all preserved.

### Database connection budget

Unchanged: **13 ≤ 15**. V2-2 adds no background tasks. The concurrency test creates tickets from both apps at the same time within the 2 + 1 pool.

### Upgrade notes (for when you deploy, in V2-5; not now)

- Back up the database (the migration is forward-only). Then run `alembic upgrade head` **once**, as `sdl_migrator`, **before** starting the V2-2 code on either app.
- Both apps must run the same version: they share the sequences and the new columns.
- No new app settings, secrets or Azure resources. Blob Storage (managed identity), LDAPS, PostgreSQL `verify-full` and Application Insights are unchanged.
- Tell the service desk that:
  - priority now comes from the requester and can't be changed by IT
  - On Hold and reopening need a reason
  - comments and work notes are posted separately from **Update**

### Tests

| | Result |
|---|---|
| Full suite, PostgreSQL 18 (verify-full), stand-in DC, Azurite | **303 passed** (266 at the end of V2-1 + 37 new) |
| Same, reversed file order | 303 passed |
| PostgreSQL 16 (TLS `require`) | 300 passed, 3 skipped (same skips as V2-1: production-mode tests need verify-full) |
| Azurite stopped | 295 passed, 8 skipped (the Azurite tests) |
| `pyflakes app tests scripts` | clean |
| Screenshots (`v2-2-screenshots/`, 23) | Local run of one package as two apps (employee and internal), development sign-in, sandbox demo database at 0003, Azurite. Sandbox only |

**New tests (37):**
- **`test_numbering.py` (5):**
  - per-type prefix and independent sequences
  - rolled-back numbers never reused (gaps allowed)
  - duplicate number refused by the database
  - **16 tickets created concurrently by 4 users on both sites**: all unique, correct prefix per type
  - sequences present and usable by the app role
- **`test_forms_v2.py` (10):**
  - field sets of form A and form B; categories vs request types; no impact/urgency
  - SLA from the chosen priority
  - missing or invalid priority → 400 with no ticket created and the form kept
  - required-by date in the past, more than a year ahead or malformed → 400
  - wrong kind refused
  - admin creates a request type (per-kind uniqueness)
- **`test_it_workspace.py` (21):**
  - form C fields and requester list
  - on-behalf incident (requester, created by, channel, history, employee sees it and is notified)
  - IT request for itself
  - 7 validation cases
  - employees and admins can't use form C
  - IT requester outside the owning team: raised view, redirect, public comments both ways, download allowed, no internal notes, Update and Post refused
  - IT creator has no confirm or reopen
  - **out-of-scope ticket invisible everywhere** (direct URL, raised URL, download, search in every queue, dashboard, update, post, comment and upload)
  - unassigned queue scoped; unrouted tickets shared
  - transfer moves access
  - **Update ignores message fields, Post ignores ticket fields** (version unchanged)
  - separate Update and Post forms; priority and category read-only
  - internal notes never in notifications, the portal or the admin CSV export
  - IT navigation entries render; the requests queue lists only requests
- **`test_migrations.py` (+1):** `test_0003_preserves_a_populated_0002_database`.

**Rewritten V1 / V2-1 tests (rules changed, nothing deleted):**
- `test_tickets.py`:
  - creation expects impact/urgency empty and P2 chosen explicitly
  - the request test expects a `REQ` number and a request type
  - the forged-fields test also forges requester, channel and group
  - On Hold and agent reopen use a **state change reason**
  - *impact/urgency recalculates priority* → **`test_priority_and_category_are_read_only_for_engineers`**
  - the concurrency test uses state fields and checks that a Post never conflicts
  - assignment-group and member-removal tests use the owning team's engineers (Hina, Usman) and assert the scope change
- `test_admin.py`: category lifecycle checks the read-only category on the engineer form; member removal checks that the removed member loses scope on unassigned tickets but keeps tickets still assigned to him.
- `test_attachments.py`, `test_ad_auth.py`, `test_rbac.py`, `test_ticket_constraints.py`, `test_db_security.py`: explicit priority, `created_by_id` on direct inserts, renamed queue label.

### Limitations and decisions to confirm

- **Unrouted tickets form a shared triage pool.** A ticket with no assignment group can be operated by every agent, until someone routes it. With the seeded categories this doesn't happen, because every category and request type has a default group. It only occurs for a category an admin creates without a default group.
- **The IT creator keeps requester capacity** on tickets logged on behalf of an employee: they can view, post public comments and download, but can't confirm or reopen. That stays with the requester.
- **Notifications are snapshots.** An engineer keeps the notifications they already received (titles and public text only, never internal notes) after a ticket leaves their scope. The notification list has no links, so it gives no access.
- **First response:** corrected after the V2-2 review; see *V2-2 correction: response SLA* below.
- **`CHG`:** the sequence exists, but the change form and lifecycle are V2-4. Creating a ticket of type `change` is refused for now.
- **Exports:** the admin CSV has no comment columns, so work notes can't leak there (tested). A JSON API doesn't exist.
- **Evidence:** everything above is sandbox evidence (PostgreSQL 16 and 18, stand-in Samba DC, Azurite). Nothing was deployed, and no Azure resource or live database was touched.

### V2-2 correction: response SLA (approved with V2-2, implemented at the start of V2-3)

- **`first_response_at` is now set only by the first public reply of an authorised engineer**, meaning an agent with engineer scope on the ticket who is not its requester.
- These **never** count:
  - assignment or "Assign to me"
  - any state change, including the automatic notifications sent for it
  - internal work notes
  - comments by the requester
  - comments by an IT person acting only in requester capacity
- Previously (V1 to V2-2), the first requester-visible state change also counted.
- The value is written with `COALESCE(first_response_at, now)`. An existing value is never overwritten: neither historical values nor a reply from a second engineer at the same moment can change it. No data migration was needed; **existing `first_response_at` values are kept as they are.**
- The engineer and admin ticket views show *"responded <time>"* or *"no engineer reply yet"*.
- **Tests** (`test_it_workspace.py`):
  - `test_first_response_is_the_first_public_engineer_reply`: assignment, state changes, On Hold, work note and requester comment leave it empty; the first public reply sets it; later replies and resolution keep it.
  - `test_requester_capacity_and_out_of_scope_posts_never_count_as_a_response`
  - `test_historical_first_response_is_preserved`

---

## V2-3: Active Directory synchronization (2 Dec 2026)

Status: **implemented in the sandbox, awaiting your review.** Nothing deployed; the live database and the real DC01 are untouched.

### What changed

| Area | Change |
|---|---|
| **Discovery before first sign-in** | A full sync reads **every member of SDL-Employees, SDL-Agents and SDL-Admins** (the groups mapped under *AD Role Mappings*) and creates the application user with the right role, so people appear under *Users* (and as possible requesters or engineers) before they ever sign in. Disabled AD accounts found in a group are listed but not created |
| **Nested groups and paging** | Members are found with the same `LDAP_MATCHING_RULE_IN_CHAIN` rule that sign-in uses, so a user in `IT-Network-Team` inside `SDL-Agents` is an agent in both places. Results are read with the LDAP paged-results control (`LDAP_PAGE_SIZE`, default 500, at most AD's 1000) |
| **Identity** | **objectGUID** is the key. User name, UPN, display name, e-mail, department and job title follow AD, each change recorded in *Account History* (source `ad_sync`, request id `dirsync-<run>`). A renamed account keeps its row. A deleted-and-recreated account (new objectGUID) is a new user; the old row is kept and retired |
| **Detected changes** | Disabled in AD → disabled here, sessions revoked. Removed from every SDL group → roles removed (the account itself stays enabled, with no access). Deleted from AD → disabled, **only after AD confirms the objectGUID no longer exists**. **Several SDL groups → conflict**: listed in the run; the person is refused at sign-in and any open session ends on its next request (V2-1 rule) until AD is fixed |
| **Safety** | Three steps: (1) read everything from AD, (2) plan, (3) apply in **one transaction** with the run record and audit row. If anything goes wrong while reading (unreachable DC, TLS failure, missing group, a page that fails, an entry without objectGUID) the run is **failed and nothing changes**, so a temporary LDAP problem or incomplete scan can never disable anyone. A worker stopping mid-run rolls back the same way |
| **Large-removal guard** | If the plan would take access away from **all** active users, or from **more than 5 and more than 25 %** of them (typical for a wrong group mapping or a mis-scoped base DN), the run is **blocked** and nothing changes. A manual *Sync Now* with **Confirm a large removal** ticked applies it (recorded on the run) |
| **History preserved** | Users are never deleted. Tickets (requester, created by, assignee), comments, attachments, team memberships, approvals later, account history and audit rows keep pointing at the same user row. Disabled users with open assigned tickets are flagged in the run (*Open work*) so an agent can reassign them |
| **Just-in-time sign-in** | Unchanged and still the fallback: a user who signs in before any sync is created then; a user discovered by sync signs in to the same row |
| **Automatic sync (internal app only)** | Each Gunicorn worker of the internal app runs one daemon thread that checks every `DIRECTORY_SYNC_CHECK_SECONDS` (60) whether a run is due. The **interval** (default 15 minutes, 5–1440) and the on/off switch are **admin settings in the database** (`app_settings`). The employee app never starts the thread; `DIRECTORY_SYNC_SCHEDULER=off` disables it on the internal app too |
| **One run at a time** | Every run (automatic or *Sync Now*) takes `pg_try_advisory_xact_lock` inside its transaction. A second worker gets *already running* (manual: a message; automatic: it skips) and an automatic run re-checks that it is still due once it holds the lock, so N workers never produce more than one run per interval. The lock is released at commit/rollback automatically, even if the process dies |
| **Admin UI** | *Sync from AD* removed from the dashboard (which now only shows the last successful sync and links to the page) and from the Users list. New **Administration → Users → Directory Synchronization** (`/admin/directory-sync`): last successful sync, last run, next automatic run, users in SDL groups; automatic on/off and interval; **Sync Now**; **run history** (trigger, result, scanned, new, updated, disabled, lost roles, conflicts, errors). Each run has a detail page listing **newly discovered users, updated users (fields), disabled users (with open work), role changes, conflicts, errors**. The user profile keeps a one-user **Refresh from AD** |
| **Audit** | `directory.sync` per run (success / failure, trigger, counts, run id; automatic runs by `system:directory-sync`), `admin.directory_sync_settings` for setting changes, `directory.refresh_user` for one-user refreshes |
| **Unchanged** | The same read-only service account (`LDAP_BIND_USER`), LDAPS with certificate and host-name verification on the same socket before the bind, no fallback to plain LDAP. No new Azure resources, no change to Key Vault, Blob Storage, PostgreSQL TLS or Application Insights |

### Migration 0004 (`0004_v2_directory_sync`)

Additive and forward-only, like 0003:
- **`directory_sync_runs`**: one row per run, written once when the run ends (trigger, status, start/end, actor, counts, error category/message, JSON details). **Append-only**: the same trigger as `audit_logs` blocks UPDATE/DELETE/TRUNCATE for every role, and `sdl_app` has SELECT and INSERT only.
- **`app_settings`**: key/JSON value, seeded with `directory_sync.auto_enabled = true` and `directory_sync.interval_minutes = 15`. `sdl_app` may SELECT/INSERT/UPDATE (no DELETE). No secrets are stored here.
- No existing table or row is changed.

**Tested on a populated 0003 database** (`test_migrations.py::test_0004_preserves_a_populated_0003_database`): AD users with roles and account history, team membership, an INC and a REQ ticket created on behalf with comments, work notes, attachment metadata, history and `first_response_at`, and audit rows. All are identical after the upgrade, the default settings exist, the runtime role can insert runs but not update/delete them or delete settings, and even the schema owner can't delete runs. The sandbox **demo** database (local container, not Azure) was upgraded 0003 → 0004 with all 35 tickets, 26 comments, 126 history rows, 10 attachments, 10 users, 10 role grants, 13 account-history and 91 audit rows preserved.

### Database connection budget (re-checked, C4)

| Consumer | Connections (worst case) |
|---|---|
| Employee app: 2 workers × (2 + 1) | 6 (no sync thread) |
| Internal app: 2 workers × (2 + 1), **including the sync thread** | 6: the thread borrows one connection **from its worker's pool** only while it checks or runs, and never opens its own; the advisory lock lives inside that transaction |
| Readiness probe | 0 extra (V2-1) |
| SSH diagnostics | 1 |
| **Total `sdl_app`** | **13 ≤ 15** (unchanged) |

Rehearsal (sandbox): the internal app under **Gunicorn with 2 Uvicorn workers**, check interval 5 s, against the stand-in DC over LDAPS. Both workers started a scheduler; over ~16 checks exactly **one** automatic run happened; `sdl_app` held 4 connections; `/health/ready` stayed 200.

A sync run also holds **one LDAP connection** (the service account) while it reads; sign-ins and revalidation are unaffected (they use their own short connections, as before).

### Upgrade notes (for when you deploy, in V2-5; not now)

- Back up, then run `alembic upgrade head` once (0003 and 0004) before starting the new code.
- `LDAP_BIND_USER` / `LDAP_BIND_PASSWORD` (Key Vault reference) are needed **on the internal app** for sync; the employee app doesn't run it. Optional: `LDAP_PAGE_SIZE`, `DIRECTORY_SYNC_SCHEDULER`, `DIRECTORY_SYNC_CHECK_SECONDS`.
- The service account needs only read access to users and groups under `LDAP_BASE_DN` (what it has today).
- The first run discovers everyone in the SDL groups; check its run page for **conflicts** and **disabled users with open work**.

### Tests

| | Result |
|---|---|
| Full suite, PostgreSQL 18 (verify-full), stand-in DC, Azurite | **330 passed** (303 at the end of V2-2 + 27 new: 21 directory sync, 1 migration, 2 append-only cases for `directory_sync_runs`, 3 response SLA) |
| Same, reversed file order | 330 passed |
| AD and sync tests run a second time against the same stand-in DC (no leftover state) | 52 passed |
| PostgreSQL 16 (TLS `require`) | 327 passed, 3 skipped (production-mode tests need verify-full) |
| Azurite stopped | 322 passed, 8 skipped (the Azurite tests) |
| Stand-in DC stopped | 278 passed, 52 skipped (every AD and sync test is marked `needs_ad`) |
| `pyflakes app tests scripts` | clean |
| Gunicorn rehearsal (internal app, 2 workers, stand-in DC) | both schedulers started, exactly one automatic run, 4 `sdl_app` connections, readiness 200 |
| Screenshots (`v2-3-screenshots/`, 10) | The internal app under Gunicorn (2 workers) against the sandbox demo database at 0004 and the stand-in DC over LDAPS; directory changes made temporarily in the stand-in DC and reverted afterwards. Sandbox only |

**New tests:**
- **`test_directory_sync.py` (21, stand-in DC):**
  - discovery before first sign-in (then JIT sign-in links to the same row); all three groups, nested member, disabled AD account not created
  - paging (page size 2, several pages per group)
  - objectGUID identity across a rename, attributes follow AD, account history tagged with the run
  - disabled in AD (sessions end, tickets kept); removed from SDL group (roles only); deleted account disabled only when AD confirms
  - conflicts reported, session ended, sign-in refused, cleared when fixed
  - **unreachable DC, bad certificate, scan interrupted mid-page, missing group → failed, nothing changed** (failed-run page says so)
  - large-removal guard blocks, confirmation applies
  - **lock**: a held lock → *already running* (manual and automatic); two concurrent runs never overlap
  - interval honoured, tick runs exactly one automatic sync when due, switch off → nothing; automatic runs audited as `system:directory-sync`
  - **scheduler starts only on the internal app** (and not without a service account or with `DIRECTORY_SYNC_SCHEDULER=off`)
  - Directory Synchronization page, Sync Now → run page, dashboard no longer has the button; settings validated and audited; agents 403, employee site 404
- **`test_migrations.py` (+1):** `test_0004_preserves_a_populated_0003_database`; head is 0004; two new tables.
- **`test_db_security.py`:** `directory_sync_runs` added to the append-only checks (runtime role and schema owner).
- **First-response correction (V2-2):** 3 tests, listed above.

**Rewritten tests:** `test_ad_auth.py::test_admin_sync_from_ad_revokes_immediately` and `test_sync_reports_missing_service_account` use *Sync Now* on the new page. The stand-in DC fixture became `configure_ad()` so both AD test files share it.

### Limitations and decisions to confirm

- **Deletion from AD vs. leaving the search base:** an account moved outside `LDAP_BASE_DN` looks the same as a deleted one (AD can't find the objectGUID under the base) and is disabled. That is the safe reading.
- **Recreated accounts:** a new AD account with an old user name is a new identity (new objectGUID). The old row is kept, renamed `name#xxxxxxxx` and disabled, as V1 already did at sign-in.
- **Disabled users' open tickets** are flagged on the run page but not reassigned automatically; an agent of the team reassigns them.
- **Guard thresholds** (all users, or more than 5 and more than 25 %) are fixed in code, not admin settings. The override is per manual run and recorded.
- **A failed automatic run** is retried at the next interval (not every minute), so a DC outage produces one failed run per interval, not a flood.
- **Evidence:** sandbox only (Samba stand-in DC with a test CA, PostgreSQL 16/18, Azurite). On DC01, check after deployment that the service account can read group membership with the in-chain rule (`python -m app.cli check ldap` and a first *Sync Now*).

---

## V2-4: Change management, team approvals and minimalist dashboards (2 Dec 2026)

Status: **implemented in the sandbox, awaiting your review.** Nothing deployed; the live database is untouched; no new Azure service.

### What changed

| Area | Change |
|---|---|
| **Change requests (form F)** | IT workspace → *Create → New Change Request*: requested by (current IT user), **implementing team** (any active team; the form shows its two configured approvers), **affected system/service**, **risk** (Low/Medium/High), **priority** (P1–P4, no default), **planned start and end** (date and time; **end must be after start**, also enforced by a database check), short description, description/business justification, **implementation, backout and test/validation plans** (all required), attachments. *Save draft* or *Submit for approval*; a refused submission still saves the draft |
| **Numbering and storage (D2)** | A change is a `tickets` row with `type='change'` and a **CHG** number from the existing `chg_number_seq`, plus a 1:1 `change_details` row. Attachments, comments, work notes, history, notifications, audit and the attachment download route are the existing mechanisms |
| **Lifecycle** | Draft → Awaiting Approval → Approved → Scheduled → Implementing → Review → Closed, with **Rejected** and **Cancelled** as explicit outcomes. Implementing records the actual start, Review the actual end, Closed requires an **outcome** (successful / successful with issues / backed out / failed) and **review notes**. Cancel requires a reason and is not possible once implementation has started. Every transition is a history row and a `change.transition` audit event |
| **Team approvers (form G)** | *Teams & Members → team → Approval configuration*: **primary and secondary approver**, policy *Both must approve* (read-only). Only enabled users whose single role is **IT agent** and who are **active members** of that team are offered and accepted; the two must differ. Nothing is hard-coded: any team, any eligible members, a person may approve for several teams. *Change Approval Owners* lists every team's configuration, its validity, and all pending approvals with an eligibility flag. Saving/clearing is audited (`admin.team_approvers_updated` / `_cleared`) |
| **Submission and snapshot** | *Submit* copies the team's **two approvers into a new round** (round 1, 2, …). Refused when: no configuration; an approver is disabled, not an agent, in several SDL groups, or no longer an active member; the two are the same person; or **either approver is the requester or the person submitting** (no self-approval). Later configuration changes **never alter an open round** |
| **Decisions (H)** | *My Pending Approvals* → the change shows the full plan and both owners (name, decision, time, comment). Only the **assigned pending approver of the current round** sees *Approve / Reject*; **a rejection needs a reason** (also a database check). Both must approve; one rejection ends the round (the other pending decision becomes *Not required*) and the change is **Rejected**. **Eligibility is checked again at decision time**: an approver who was disabled by directory sync, removed from the team, or given a second SDL role is refused (and the refusal is audited) |
| **Resubmission** | A rejected change can be **revised** (any edit returns it to Draft) or **resubmitted directly**; either way a **new round** with a fresh snapshot is required. All rounds stay visible, newest first |
| **Material edits (D4)** | Editing any form field (team, system, schedule, risk, priority, title/description, plans) in Awaiting Approval, Approved, Scheduled or Rejected **invalidates the current round** (approvals given stay as history), returns the change to **Draft**, notifies the round's approvers and requires a new round. Saving without a real change keeps the approvals. **No material edits once Implementing has started** |
| **Implementation guard** | *Schedule* and *Start implementation* need the **current** round approved by **both** approvers (the buttons are disabled otherwise and the server refuses forged requests) |
| **Reassignment (D5)** | An administrator can **reassign an unavailable pending approver** on the change's oversight page, with a **mandatory reason**, to another eligible member who is neither the requester/submitter nor the other approver. The old decision is kept as *Reassigned*; the slot still needs a decision; **two approvals are still required** (`approval.reassigned` audit). Admins can never approve |
| **Who may do what** | Requester/creator and **active members of the implementing team** manage the change (edit, submit, assign an implementer from the team, progress, cancel, upload). Viewers additionally include the implementer and anyone who is or was an approver. **Internal work notes: implementing team only** (a requester outside the team never sees them, and notes never go into notifications). Everyone else: 404 (page, actions, downloads). **Admins:** read-only *All Changes* and change pages, configuration and reassignment only. **Employees:** no access (the employee app doesn't mount the IT workspace) |
| **Concurrency and forgery** | Every action locks the change row (`SELECT … FOR UPDATE`) and compares the form's version, so a double-clicked *Submit* or a stale tab gets "updated by someone else" and nothing happens twice. Decisions are serialised the same way: two approvers at once → one consistent transition; the same approver twice → the second is refused. Partial unique indexes back this up (one pending round per change; one live decision per slot and per approver). A forged decision id, round or action is refused server-side |
| **No SLA for changes** | Changes have no SLA policy or due dates. Incident/request reports, SLA figures, overdue counts, the CSV export, incident queues, search and *My Raised Tickets* exclude them; `/agent/tickets/CHG…` and `/admin/tickets/CHG…` redirect to the change page |
| **IT navigation** | Dashboard, My Assignments, My Team Queue, Unassigned Tickets, Incidents, Service Requests, **Change Requests**, My Raised Tickets, **My Pending Approvals**, **Approval History**, Notifications; *Create*: New Incident, New Service Request, **New Change Request**. *Change Requests* views: active in my scope, my team's, requested by me, assigned to me, all in my scope |
| **Admin navigation** | Dashboard, All Tickets, Overdue Tickets, **All Changes**, Users, Directory Synchronization, Teams & Members, **Change Approval Owners**, Categories & Request Types, SLA Policies, AD Role Mappings, Audit & Account History, Reports & Health |
| **Notifications** | Approvers on submission and reassignment; requester on each decision, approval, rejection, transition, invalidation and cancellation; implementer on assignment and transitions; approvers when their round is invalidated, cancelled or no longer needs them |

### Dashboards (your UI requirement)

One card style for all three: same size, white surface, thin neutral border, accent only on hover/focus, **red only for overdue counts and failures**. Every card links to its filtered list; all values come from the database.

| Dashboard | Content |
|---|---|
| **Admin** | Six cards: Open Incidents, Open Service Requests, Active Changes, Pending Approvals, Overdue Tickets, Active Users. One compact *Open / Resolved / Closed* table (the Open column equals the cards). Compact health: PostgreSQL (connected, TLS mode), Active Directory (last sync outcome), Blob Storage (one-item listing with the app's identity, cached 2 minutes per worker; never probed per request). Last successful directory sync with a link. **Removed:** configuration counts, role counts, sign-in statistics, recent administrative changes, audit tables (all still on their own pages) |
| **IT workspace** | Four cards: My Assigned Tickets, My Team Queue, Overdue in My Scope, My Pending Approvals. Compact *My active assignments* (6) and *Pending approvals* (6). Everything uses the V2-2 scope rules |
| **Employee portal** | Two actions (Report an incident, Raise a service request), three metrics (Open, Resolved awaiting confirmation, Closed), compact recent tickets (5). No infrastructure or admin information |

### Migration 0005 (`0005_v2_changes_and_approvals`)

Additive and forward-only:
- `tickets`: type check now allows `change`; the **status check is type-aware** (incidents/requests keep exactly their V1 statuses; changes use the change statuses); `category_id` nullable **for changes only** (check); a change must have an implementing team (check).
- `change_details` (1:1, end > start check, risk/outcome checks), `team_approvers` (composite FKs to `team_members`, distinct-approvers check), `approval_rounds` (unique per change and round number; one pending round per change), `approval_decisions` (one live decision per slot and per approver; a rejection needs a comment).
- Grants: `sdl_app` gets SELECT/INSERT/UPDATE on the new tables, **no DELETE** on change details, rounds or decisions; DELETE only on `team_approvers` (clearing a configuration).
- No existing row is changed.

**Full upgrade path tested** (`test_migrations.py::test_full_upgrade_path_0002_to_head_preserves_every_record`): a populated **0002** database (AD users with roles and account history, team membership, four tickets with **SLA policy, response/resolution targets, first responses, resolutions and reopen counts**, public comments and work notes, attachment metadata, ticket history, notifications, audit records) is upgraded through 0003, 0004 and 0005. **Every pre-existing column of every pre-existing row in all 14 V1 tables is identical**; incident statuses stay strict; the runtime role can draw INC and CHG numbers. The 0003 and 0004 step tests still run on their own. The sandbox demo database (local container) went 0004 → 0005 with all 35 tickets, 26 comments, 126 history rows, 10 attachments, 17 users, 67 account-history and 117 audit rows preserved.

### Connection budget

Unchanged (**13 ≤ 15**): change management adds no background work or connections; each action uses the request's pooled connection (the row lock lives in that transaction).

### Upgrade notes (V2-5)

- Back up; run `alembic upgrade head` once as `sdl_migrator` (0003, 0004, 0005) before starting the new code on either app.
- After deployment: configure two approvers for every team that implements changes (*Teams & Members → Approval configuration*), then check *Change Approval Owners*.
- Directory sync rollout: **deploy with `DIRECTORY_SYNC_SCHEDULER=off`, run *Sync Now* and verify against DC01, then switch the scheduler on** (`AZURE_DEPLOYMENT.md`, Part M).

### Tests

| | Result |
|---|---|
| Full suite, PostgreSQL 18 (verify-full), stand-in DC, Azurite | **375 passed** (330 at the end of V2-3 + 45 new) |
| Same, reversed file order | 375 passed |
| PostgreSQL 16 (TLS `require`) | 372 passed, 3 skipped (production-mode tests need verify-full) |
| Azurite stopped | 367 passed, 8 skipped (the Azurite tests) |
| Stand-in DC stopped | 323 passed, 52 skipped (the AD and sync tests) |
| `pyflakes app tests scripts` | clean |
| Screenshots (`v2-4-screenshots/`, 21) | Both apps from one package against the sandbox demo database at 0005, stand-in DC over LDAPS (automatic sync on), Azurite; development sign-in. Sandbox only |

New tests (**45**):
- **`test_changes.py` (40):** form fields and access (employee 404, admin 403); draft with CHG number and no SLA; 11 required-field cases; end after start; submission needs a configuration; snapshot and notifications; requester or submitter can't be an approver; configuration changes don't touch an open round; **full lifecycle to Closed**; rejection needs a reason, revision and **round 2**; direct resubmission; only the assigned pending approver decides (forged id, requester, admin, double submission, bad action); old-round decisions refused; **material edits invalidate approvals** (awaiting, approved, scheduled); an unchanged save keeps approvals; no material edits or cancellation after implementation starts; cancellation; stale forms (409); **removed team member can't approve → admin reassignment** (invalid targets refused, reason required, two approvals still needed); **disabled or role-conflicted approver refused, submission refused while an approver is ineligible**; configuration validation and audit; **both approvers at the same moment**; **double-click decision and duplicate submission**; scope and work-note isolation; admin read-only oversight; exclusion from incident queues, reports, CSV and SLA; attachments on changes; pending approvals and approval history pages.
- **`test_dashboards.py` (4):** the admin dashboard's six real KPIs and absence of clutter; the IT dashboard's four KPIs inside scope; the portal's two actions and three metrics; the Blob indicator's cache.
- **`test_migrations.py` (+1):** the full 0002 → 0005 path.

**Adjusted tests:** `test_admin.py` (report totals exclude changes; the dashboard no longer shows SLA configuration), `test_rbac.py` (other `permission.denied` events may carry other details), `test_migrations.py` (head 0005, four new tables). A test fixture keeps the admin dashboard's Blob probe from reaching any real storage account.

### Limitations and decisions to confirm

- **Drafts are fully validated** (all required fields on *Save draft*), which keeps the database constraints simple; an incomplete idea can't be saved as a draft.
- **Who progresses a change:** requester and active members of the implementing team (D5). There is no separate "change manager" role or CAB.
- **An approver's approval stands** if they are disabled or leave the team **after** approving; only pending decisions are re-checked. Admins see ineligible pending approvers on *Change Approval Owners*.
- **Reassignment is per pending slot** and only by administrators; there is no automatic escalation or reminder.
- **No scheduling conflicts or blackout windows** are checked; planned start may be in the past (useful for recording an emergency change).
- **Changes are not in the CSV export or SLA reports** by design; a change report is not part of the agreed scope.
- **Evidence:** sandbox only (PostgreSQL 16/18, stand-in DC, Azurite).

---

## V2 final release: regression, rehearsal, deployment guide and packaging (2 Dec 2026)

Status: **final application delivery.** Features frozen. Bicep, GitHub publishing and the live deployment are done by you; nothing here touched Azure, the live database or DC01.

### Defects found and fixed (no new features)

| Defect | Found by | Fix |
|---|---|---|
| On phones the side navigation was drawn open on every page load and then slid away (JavaScript collapsed it after rendering), briefly covering the dashboards | Final UI review at 390 px | Closed by default on small screens in CSS; the menu button opens it (`nav-open`). Wide screens unchanged |
| On phones the compact dashboard lists squeezed titles into a narrow column | Final UI review | Below 560 px only the last meta column (e.g. *Overdue*, time) is shown; full details stay in the lists |

No functional, security or data defect was found in the final regression and rehearsal.

### Added for the release
- `tests/test_final_regression.py` (5): many users signed in at once in parallel, the same user on two devices with independent logout, employee and internal sessions in one browser profile, disabling one user ends only that user's sessions, two agents updating one ticket at the same moment.
- `scripts/make_deploy_zip.py` builds `dist/servicedesk-lite-v2-deploy.zip` (one package for both apps; files at the root).
- `docs/AZURE_DEPLOYMENT.md` rewritten as the V2 upgrade guide for the existing environment; `docs/FINAL_REGRESSION_REPORT.md`.

The regression matrix, the two-app rehearsal and the known limitations are in **FINAL_REGRESSION_REPORT.md**.
