# ServiceDesk Lite V2: final regression report (2 Dec 2026)

**Scope:** the final V2 release (features frozen after V2-4). Everything below is **sandbox** evidence. Nothing was deployed to Azure, the live PostgreSQL database was not touched, and the real DC01 was not contacted. Live confirmation is the acceptance checklist in `AZURE_DEPLOYMENT.md` (Part N), which you run.

| Sandbox component | Stands in for |
|---|---|
| PostgreSQL 18 (Docker, TLS `verify-full` with a test CA) and PostgreSQL 16 (TLS `require`) | Azure Database for PostgreSQL `psql-sdl-prod-019` |
| Samba AD DC `dc01.cryptiq.internal` over LDAPS with a test CA (`CRYPTIQ` domain, SDL groups, a nested group, a disabled account) | DC01 |
| Azurite blob emulator over HTTPS with OAuth | `stsdlprod01` / `attachments` |
| A local App Service managed-identity endpoint (`IDENTITY_ENDPOINT` / `IDENTITY_HEADER`), one identity per app | The two system-assigned managed identities |
| A local Application Insights ingestion endpoint | The existing Application Insights resource |
| Gunicorn with 2 Uvicorn workers per app, HTTPS | App Service (B1), TLS terminated by the front end |

## 1. Automated regression matrix

| Run | Result |
|---|---|
| PostgreSQL 18 (verify-full), stand-in DC, Azurite | **380 passed** |
| Same, reversed test-file order | **380 passed** |
| PostgreSQL 16 (TLS `require`) | **377 passed, 3 skipped** (3 production-mode tests need verify-full) |
| Azurite stopped | **372 passed, 8 skipped** (the Azurite tests skip) |
| Stand-in DC stopped | **328 passed, 52 skipped** (every AD and sync test is marked `needs_ad` and skips) |
| `pyflakes app tests scripts` | **clean** |

### Coverage of the requested areas

| Area | Automated evidence |
|---|---|
| Three roles; strict public/internal isolation | `test_rbac.py` (route matrices over every registered route of both apps, wrong-site refusal without a session, conflicts), `test_app_mode.py`, `test_ad_auth.py` (real LDAPS sign-ins on the wrong site) |
| Independent concurrent sessions, many users | `test_final_regression.py::test_many_users_signed_in_at_once_stay_independent` (6 users, parallel requests) |
| Same user on several devices; logout isolation | `test_final_regression.py::test_same_user_on_two_devices_and_independent_logout` |
| Employee and internal sessions in one browser profile | `test_final_regression.py::test_employee_and_internal_sessions_in_the_same_browser_profile`; `test_sessions.py::test_cookie_from_one_site_is_useless_on_the_other` |
| Disabling / role revocation end sessions | `test_sessions.py` (disabled, role revoked, all roles removed, admin revoke), `test_final_regression.py::test_disabling_one_user_ends_only_their_sessions`, `test_ad_auth.py` (revalidation), `test_directory_sync.py` (sync disables / removes roles / conflict → session ends) |
| Concurrent ticket creation, updates, approval decisions | `test_numbering.py` (16 concurrent creations on both sites), `test_final_regression.py::test_two_agents_update_the_same_ticket_at_the_same_moment`, `test_tickets.py::test_concurrent_agent_edits_do_not_lose_updates`, `test_changes.py::test_both_approvers_at_the_same_time`, `test_double_click_and_duplicate_submission`, `test_stale_forms_are_refused` |
| Incident, service request and change lifecycles | `test_tickets.py` (full lifecycle, transitions, on hold, reopen, cancel), `test_forms_v2.py`, `test_it_workspace.py`, `test_changes.py::test_full_lifecycle` |
| First-response and resolution SLA | `test_it_workspace.py::test_first_response_is_the_first_public_engineer_reply` (+ 2), `test_forms_v2.py::test_sla_follows_the_chosen_priority`, `test_tickets.py` (SLA targets), `test_admin.py::test_reports_and_overdue` |
| Team scope, attachment security, work-note protection | `test_it_workspace.py::test_out_of_scope_tickets_are_invisible_everywhere`, `test_attachments.py`, `test_changes.py::test_scope_and_work_notes`, `test_attachments_on_changes`, `test_internal_notes_never_reach_requesters_or_notifications` |
| Manual and automatic AD synchronization | `test_directory_sync.py` (21, stand-in DC: discovery, paging, nesting, objectGUID, disable, removal, conflicts, failure safety, guard, lock, interval, internal-only scheduler) |
| Two approvals, rejection, resubmission, invalidation, reassignment | `test_changes.py` (40) |
| Migration path 0002 → 0005; record and audit preservation | `test_migrations.py::test_full_upgrade_path_0002_to_head_preserves_every_record` (every pre-existing column of every row in all 14 V1 tables), plus the 0003 and 0004 step tests |
| PostgreSQL, LDAPS, Blob integrations | `test_db_security.py`, `test_ldap_tls.py`, `test_ad_auth.py`, `test_blob_azurite.py` (real SDK against Azurite) |
| Application Insights; distinct role names | `test_app_mode.py::test_telemetry_role_name_per_app`; rehearsal §2 (exporter output captured) |
| Three dashboards with real, scoped data | `test_dashboards.py` (4) |

## 2. Two-application deployment rehearsal (production-compatible, sandbox)

**Package:** `dist/servicedesk-lite-v2-deploy.zip` unpacked once; **both** apps started from that one folder.

**Database path:** a new database was migrated to **0002 with the V1 deployment package** (`servicedesk-lite-deploy.zip`, Phase 6) and populated with V1 data: V1 seed users, tickets, comments, work notes and history, plus three V1 attachments (real blobs in Azurite with metadata) and V1-style audit and account-history rows. Then `python -m app.dbsetup migrate` from the **V2** package ran **once as `sdl_migrator`**: `0002 → 0003 → 0004 → 0005 (head)`. A row-by-row checksum of all **14 V1 tables** (pre-existing columns; for `categories` the pre-existing rows) was **identical** before and after.

**App settings** (as in `AZURE_DEPLOYMENT.md` Part D): `ENVIRONMENT=production`, `AUTH_MODE=ldap`, `APP_MODE=employee` / `internal`, **separate session secrets**, `DB_SSLMODE=verify-full`, `DB_POOL_SIZE=2`, `DB_MAX_OVERFLOW=1`, LDAPS with the CA certificate and the read-only service account, Blob through `ManagedIdentityCredential` (separate identity per app), Application Insights connection string, `DIRECTORY_SYNC_SCHEDULER=off`. Startup: `gunicorn -w 2 -k uvicorn.workers.UvicornWorker app.main:app … --forwarded-allow-ips="*"` (plus a sandbox TLS certificate).

**End-to-end checks (first run: 30/30 passed)**

| Check | Result |
|---|---|
| Both apps `/health/ready` | 200 |
| Employee signs in on the public app (LDAPS); cookie `sdl_session`, Secure, HttpOnly, SameSite=Lax, host-only | Pass |
| Agent and admin refused on the public app; employee refused on the internal app; no authenticated session | Pass |
| Admin signs in on the internal app (`sdl_internal`); public app has no `/agent` `/admin`; internal app has no `/portal` | Pass |
| `X-Robots-Tag: noindex` and `robots.txt` | Pass |
| Scheduler off → no automatic runs; manual *Sync Now* over verified LDAPS | Pass (6 scanned, 2 discovered before first sign-in, 0 conflicts) |
| Admin adds the AD agent to Service Desk | Pass |
| Incident with explicit P2 and an attachment; blob stored via managed identity; requester downloads it | Pass |
| A **V1** attachment is still downloadable after the upgrade (admin oversight); another employee gets 404 | Pass |
| P2 SLA targets 30 min / 8 h; work note doesn't count as first response; first public reply does | Pass |
| Requester sees the reply, never the work note | Pass |
| Dashboards: admin 6 KPIs, IT 4 KPIs, employee 3 metrics; admin health PostgreSQL / AD / Blob all green | Pass |
| Logout ends only that device's session (same user's other device, other users unaffected) | Pass |
| **Connection budget:** 24 concurrent clients on both apps + a directory sync during the load | **peak 12 `sdl_app` connections** (= 2 apps × 2 workers × (2 + 1); limit 15) |
| Readiness after the load | 200 on both |

**Automatic synchronization:** after the manual verification, the internal app was restarted with `DIRECTORY_SYNC_SCHEDULER=on` (2 workers, check every 10 s, interval 5 min). Both workers started a scheduler; the first automatic run happened **3 s after it became due** (success); **exactly one** automatic run after 45 s more (≥ 4 checks per worker).

**Telemetry:** the Azure Monitor exporter delivered requests, dependencies (PostgreSQL, HTTP), traces and metrics under exactly two role names, **`sdl-employee`** and **`sdl-internal`** (≈15,000 items). The first run also delivered 2 exception items per app that could not be reproduced on a second full run (0 exceptions) and match no error in either app's log; treat any exception in Application Insights during acceptance as worth a look (KQL in the guide, Part M).

## 3. Final UI review

58 page views (the main pages of all three roles at phone width 390 px and desktop 1366 px): all HTTP 200, **no horizontal overflow, no console errors**. Two cosmetic defects were found and fixed (mobile navigation sliding on load; compact lists on phones), see `V2_CHANGES.md`. Dashboards: admin 6 KPI cards + one overview + health + last sync; IT 4 KPI cards + assignments + approvals; employee 2 actions + 3 metrics + recent tickets.

## 4. Known limitations (accepted unless stated)

- **Sandbox only:** Azure App Service, Key Vault references, managed identities, the private endpoint, VNet routing, DC01's certificate and Application Insights ingestion are confirmed only by the live checks in the guide.
- **Signed-cookie sessions:** logging out clears that browser's cookie; a copy of a cookie taken before logout stays valid until it expires (max 8 h) unless the user's sessions are revoked (admin *Revoke sessions*, disable, role change).
- **V2 is forward-only:** going back to V1 after the migration needs a point-in-time restore (data since the restore point is lost).
- From V2-2 / V2-3 / V2-4 (approved): shared triage pool for unrouted tickets; IT creators keep requester capacity; notifications are snapshots; an account moved outside `LDAP_BASE_DN` is treated as deleted; recreated AD accounts are new identities; disabled users' open tickets are flagged, not reassigned automatically; fixed large-removal guard thresholds; drafts must be complete; no change manager / CAB, schedule-conflict checks or change reports; approvals already given stand if the approver later leaves; reassignment is manual.
- **Two unexplained exception telemetry items** in the first rehearsal run (see §2).
