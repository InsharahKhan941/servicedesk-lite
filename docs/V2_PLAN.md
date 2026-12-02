# ServiceDesk Lite V2: phased plan and requirements-to-tests mapping

Status: **approved 2 Dec 2026** (with the clarifications in § 2a). **V2-1 to V2-4 implemented and accepted. Final phase (V2-5 deployment preparation + V2-6 regression, combined) delivered** (see V2_CHANGES.md and FINAL_REGRESSION_REPORT.md). Bicep, infrastructure-as-code validation, GitHub publishing and the live deployment were moved to the project owner on 2 Dec 2026. Based on *SDL_V2_Claude_Prompt.md* / *SDL_V2_Requirements_and_Form_Designs.docx* (2 Dec 2026) and an inspection of the current source:
- V1, Phase 6 package: 238 tests passing
- schema at migration `0002`

## 1. What V2 changes in the current code

| Area | V1 today | V2 target |
|---|---|---|
| Roles | Admin includes agent; everyone gets the employee portal; several groups give several roles | **Exactly one effective role.** Several mapped groups → sign-in refused with a conflict message and audit event. No inheritance, no console switcher |
| Deployment | One app, three consoles | **Same package, two apps:**<br>• `APP_MODE=employee` (public `app-sdl-prod-1`, employees only, `/portal`)<br>• `APP_MODE=internal` (private `app-sdl-internal-01`, agents `/agent`, admins `/admin`)<br>Missing or invalid mode → won't start in production |
| Admin | Can work tickets | **Read-only oversight** of tickets and changes, plus configuration. No ticket editing, no implicit approval, not an assignable engineer |
| Numbering | One sequence `INC…` for incidents and requests | `INC`, `REQ`, `CHG`, each with its own atomic sequence, started above existing values. Legacy INC-numbered requests unchanged |
| Priority | Impact × Urgency matrix; agents can change it | **Explicit P1–P4 chosen by the requester** (no default). Impact and urgency kept for legacy rows only. Read-only for IT afterwards |
| Forms | One incident/request form | Separate incident form (A) and request form (B); IT on-behalf form (C) with *Requested for*, *Created by* and *Channel* |
| Ticket update | One form for fields + comment + work note | **Update** (fields only: group, engineer, state, resolution) and **Post** (message only, public or internal) are separate forms and endpoints with server-side allowlists |
| IT scope | Agents see and work on every ticket | Team-scoped queues (see decision D1) |
| Changes | None | Change requests (F), lifecycle, two configured approvers per team, approval rounds (G, H) |
| Directory | Sync re-reads known users | Discovery of mapped-group members **before first sign-in**:<br>• paged and nested<br>• safe deactivation only after a complete scan<br>• conflict detection<br>• run history<br>• automatic sync in the internal app only, with a PostgreSQL lock across workers |
| Infra | Portal guide | Plus **Bicep** (`infra/`): existing-resource references, both sites, identities, endpoint, DNS, role assignments |

## 2. Design decisions (my recommendations; please confirm or change)

**D1. IT staff ticket scope** ("authorized queue only", "team scope")
- **Recommended:** an IT agent can **view and update** tickets that are:
  - in one of their active teams
  - not yet routed to a group (*Unassigned tickets*, the triage pool)
  - assigned to them, or raised by them
- They may **route** a ticket to **any** active team (a hand-off). They may assign an engineer only from the target team. After a hand-off the ticket leaves their scope, unless they're a member of that team.
- Anything else returns **404**, including direct URLs, attachments and search.
- Alternative: IT can *view* every ticket but update only those in scope.

**D2. Changes stored as tickets.** A change is a `tickets` row with `type='change'` and number `CHG…`, plus a 1:1 `change_details` table.
- **Reused as-is:** attachments, comments and work notes, field history, notifications, audit and permissions.
- **Not shared with incidents:** change states have their own transition table, and incident SLAs and incident reports exclude changes.

**D3. Request types are configurable.** They're stored in `categories` with `kind = incident | request`.
- Seeded with: Software license, Application access, Equipment, Shared folder, Other.
- Admin → **Categories & Request Types** manages both, including the default team for routing.
- On the request form, *Requested item or service* is stored as the short description and *Business justification* as the description. *Required by* is a new date column.

**D4. Material edits after submission** (team, system, schedule, risk, priority, scope or plans):
- **Recommended:** the open round is marked *invalidated*, the change goes back to **Draft** (history kept), and the requester resubmits, which starts round *n+1* with a fresh owner snapshot.
- Allowed in Awaiting Approval, Approved, Scheduled and Rejected. Not allowed once Implementing has started; cancel the change instead.

**D5. Who may progress a change:**
- The requester, and active members of the implementing team. An optional implementer must be an active member of that team.
- **Approved → Scheduled → Implementing** requires a round with **both** approvals still valid.
- An admin can **reassign a pending approver** (audited) when an owner leaves or is disabled. There's no bypass.

**D6. Approver eligibility:**
- An approver must be an **enabled user with the IT Agent role** who is an **active member** of that team.
- The two approvers must be different people. Admins are never eligible.
- **The requester can't be either owner of the round** (as the spec says: the submission is refused).

**D7. Automatic sync** runs only in the internal app.
- Every Gunicorn worker checks once a minute, but only the holder of a PostgreSQL advisory lock runs a sync, and only when the interval has elapsed.
- The interval is stored in the database and edited on the Directory Synchronization page (default 15 minutes, minimum 5). *Sync Now* uses the same lock.

**D8. Existing production data:**
- Nothing is deleted or renumbered.
- **Admins' team memberships stay** for history but no longer count as eligible. Tickets assigned to an admin keep the assignment and appear in team queues for an agent to take over.
- **Users in more than one SDL group lose access** at their next sign-in, revalidation or sync, until AD is fixed. **Check AD before upgrading** (Upgrade guide § 1).

**D9. Database connection budget:**
- Two apps × 2 workers × (pool 3 + overflow 2) = 20, above the `sdl_app` limit of 15.
- **Recommended:** `DB_POOL_SIZE=2` and `DB_MAX_OVERFLOW=1` on both apps (12 maximum). There's no database or role change.

**D10. Separate cookies:**
- `sdl_session` (employee) and `sdl_internal` (internal), both host-only (no `Domain`), `Secure`, `HttpOnly`, `SameSite=Lax`, each with its own `SESSION_SECRET`.
- Telemetry `cloud_RoleName` is `sdl-employee` or `sdl-internal`.
- Both apps send `X-Robots-Tag: noindex, nofollow` and serve `/robots.txt` (disallow all).

### 2a. Clarifications from the approval (2 Dec 2026), binding for the later phases

**C1. Requester vs engineer (refines D1, V2-2)**
- Every IT user acts in one of two capacities on a ticket:
  - **Requester:** a ticket they raised. They may **view it, track it and post public comments**, but they get **no** operational rights: they can't change assignment, state, resolution or other fields, and they can't read internal work notes, unless they also hold engineer scope on it.
  - **Engineer:** the ticket is in one of their active teams, or assigned to them. Operational rights follow team authorisation.
- A transfer to another team moves operational access to that team. Engineers of the previous team lose it unless they're members of the new team.
- **Unrouted or unassigned tickets** are shown only within each IT user's authorised scope. A restricted ticket of another team is never exposed through an "unassigned" view.

**C2. Approvers (V2-4)**
- Every team has **its own two approvers**, configured in the application, with no hard-coded teams, owners or identities.
- Both must approve, and neither may be the requester.

**C3. Roles (V2-1, done):** accounts in several mapped SDL groups are refused and audited. Administrators remain administrators without IT staff privileges.

**C4. Database connections (V2-1, done):**
- `DB_POOL_SIZE=2` and `DB_MAX_OVERFLOW=1` on both apps, now also the code defaults.
- The budget, including background work, is documented in V2_CHANGES.md and re-checked in V2-3.

**C5. Deployment:** two web apps on the existing B1 plan. The public app is employee-only. The internal app is for IT staff and admins only, with a private endpoint and public access disabled. Existing integrations are preserved.

### Lab prerequisite this creates (please check)
For a two-owner approval demo, a team needs **two eligible owners who aren't the requester**. Because admins can't approve, real AD currently has only **one** agent, `bilal.it`. You'll need **at least two more `SDL-Agents` accounts** (for example `hina.it` and `usman.it`) to demonstrate approvals.

## 3. Phases (each ends with tests, a short report and a pause for your review)

| Phase | Content | Migration |
|---|---|---|
| **V2-1 Role and mode isolation** | `APP_MODE`; single-role mapping and conflicts (sign-in, revalidation, sync); mode gate at sign-in, on every route, attachment, notification and search; no console switcher; admin read-only ticket views (`/admin/tickets`); separate cookie names and secrets; noindex and robots.txt; telemetry role names; production refuses a missing or invalid mode | none |
| **V2-2 Incidents, requests, communication** | `INC`/`REQ`/`CHG` sequences; `created_by` and `channel`; incident form (A), request form (B), IT on-behalf form (C); explicit priority and SLA; read-only priority for IT; Update/Post split (D, E); team-scoped IT queues and navigation (D1); *My raised tickets*; request types (D3) | **0003** (sequences, `created_by_id`, `contact_channel`, `required_by`, nullable impact/urgency, `categories.kind` + request types, `type`/`status` checks extended) |
| **V2-3 Directory synchronization** | Paged, nested discovery of mapped groups; create, update or disable by objectGUID; conflicts; deactivation only after a complete successful scan; `directory_sync_runs` history; DB-locked manual and automatic sync (internal only); Directory Synchronization page (J) | **0004** (`directory_sync_runs`, `app_settings`) |
| **V2-4 Changes and approvals** | Change form (F) and lifecycle; team approver configuration (G) and *Change Approval Owners*; rounds and decisions with snapshot, uniqueness, concurrency; invalidation (D4); reassignment (D5); *My pending approvals*, *Approval history* (H); notifications and audit; admin dashboard (I) | **0005** (`change_details`, `team_approvers`, `approval_rounds`, `approval_decisions`) |
| **V2-5 Bicep and deployment** | `infra/main.bicep` + modules (existing references or explicit provisioning, parameterised, no secrets), `bicep build` validation, what-if instructions; two-app upgrade guide; environment tables per app; live acceptance checklist; GitHub-ready repo | none |
| **V2-6 Regression and delivery** | Full suite (both orders, PG16, without Azurite), two-app startup rehearsal, screenshots of every revised form and the approval flow, changelog, limitations, final ZIP and deploy ZIP | none |

**Migrations:**
- They're additive only. Existing rows are backfilled: `created_by_id = requester_id`, `contact_channel = 'portal'`, existing categories become `kind = 'incident'`.
- The new INC sequence starts above the highest existing `INC` number, and the REQ and CHG sequences start above any existing `REQ`/`CHG` numbers (none today).
- **Grants:** new tables inherit `sdl_app`'s default SELECT/INSERT/UPDATE privileges, and new sequences get an explicit `GRANT USAGE, SELECT` to `sdl_app`. `sdl_app` gets no DELETE (only `team_approvers` rows are replaced in place).
- **Run once,** by an operator, from the internal app's SSH: `python -m app.dbsetup migrate --host psql-sdl-prod-019.postgres.database.azure.com`. Never at start-up.
- Every migration is tested on a copy of a `0002` database that already holds tickets, attachments and history.

**Existing tests:** many V1 tests assume an admin can use `/agent`, or that agents can see every ticket. They'll be rewritten to the V2 rules, not deleted. Every change will be listed in the changelog.

## 4. Requirements-to-tests mapping

The numbers refer to the spec sections. **Auto** means automated tests in the sandbox. **Live** means a step on the Azure acceptance checklist, run by you.

| # | Requirement | Planned tests (file → what is checked) | Phase |
|---|---|---|---|
| 2.1 | Two apps, one package, `APP_MODE` controls functionality; invalid mode refused in production | `test_app_mode.py`: start-up refused without a mode or with an unknown one in production; employee mode exposes only `/portal`; internal mode only `/agent` and `/admin` (other paths 404); both modes from one package | 1 |
| 3.1 | Employee app accepts only the employee role; internal app only agent or admin; **a denied role gets no session** | `test_app_mode.py`: AD (stand-in DC) and dev users in the wrong mode → refused, **no session cookie**, `login.denied_mode` audit row | 1 |
| 3.2 | One effective role; several groups → fail closed with a conflict message and audit | `test_roles_v2.py`: user in SDL-Agents and SDL-Admins → refused + `login.role_conflict`; an existing session is revoked at revalidation and by sync; stand-in DC test with a real two-group user | 1, 3 |
| 3.3 | No admin inheritance; admin has read-only oversight | `test_roles_v2.py`: admin GET `/admin/tickets/{n}` 200 but every POST to ticket, change, assignment and approval endpoints → 403; admin can't be added to a team or chosen as an engineer or approver | 1, 2, 4 |
| 3.4 | Enforced on every route, API, attachment, search, notification and direct URL; forged requests | `test_rbac.py` (rewritten): route-matrix test that walks **every** registered route × role × mode; attachment download out of scope → 404; search results scoped; notification links scoped; forged form fields ignored | 1, 2 |
| 3.5 | Separate secrets and cookies: Secure, HttpOnly, SameSite, host-only; CSRF, logout, expiry kept; bounded revalidation | `test_sessions.py`: cookie name and flags per mode, no `Domain`; a cookie signed by the employee app is rejected by the internal app; existing expiry, revocation and CSRF tests kept | 1 |
| 3.6 | No authorisation based on X-Forwarded-For | `test_app_mode.py`: a forged `X-Forwarded-For: 10.x` doesn't change any access decision | 1 |
| 4.1 | INC, REQ, CHG with independent atomic sequences, started above existing values | `test_numbering.py`: per-type format; **concurrent creation** (threads → no duplicates or gaps across types); unique constraint; migration test starts INC above the highest existing number | 2 |
| 4.2 | Legacy numbers and links unchanged | `test_migrations.py::test_0003_preserves_records`: tickets, numbers, links, history, comments and attachment metadata identical after upgrade | 2 |
| 4.3 | Requester separate from created-by; channel recorded | `test_tickets_v2.py`: IT creates on behalf (form C) → requester = employee, created_by = agent, channel recorded; requester sees it in their portal | 2 |
| 5.1 | Incident form A, request form B; required fields; no impact/urgency | `test_forms_v2.py`: field set of each form; missing required fields refused; impact/urgency ignored if forged | 2 |
| 5.2 | Explicit priority, no default; SLA uses it; legacy impact/urgency never override | `test_forms_v2.py`: no priority → 400; P1–P4 → SLA from that policy; forged impact/urgency don't change priority; legacy rows display unchanged | 2 |
| 5.3 | Employee can view, comment, attach, confirm or cancel own records | existing portal tests adapted | 2 |
| 6.1 | IT navigation (Dashboard … Notifications); IT creates all three types | `test_it_workspace.py`: navigation entries and their pages render; IT can create INC, REQ and CHG | 2, 4 |
| 6.2 | Engineer update: only group, engineer, state, resolution; priority read-only; valid transitions; eligible engineer | `test_it_workspace.py`: allowlist (forged priority, category or title ignored); invalid transition refused; non-member or admin engineer refused; resolution requires code and notes | 2 |
| 6.3 | **Update never posts drafts; Post never commits fields** | `test_it_workspace.py`: Update with a message field → no comment; Post with group, state or priority fields → no field change; separate endpoints | 2 |
| 6.4 | Internal notes excluded from employee UI, API, notifications and exports | `test_it_workspace.py`: employee page, JSON error paths, notification body, CSV export never contain the internal note | 2 |
| 6.5 | Team scope (D1) | `test_it_workspace.py`: out-of-scope ticket → 404 (page, attachment, update, post); routing hand-off removes it from scope | 2 |
| 7.1 | Change form F with required fields; end after start | `test_changes.py`: required fields; end ≤ start refused; draft save without approvals | 4 |
| 7.2 | Lifecycle with Rejected and Cancelled terminal; resubmission keeps history | `test_changes.py`: full path Draft → … → Closed; reject → revise → round 2 → approve; cancel; every transition in history | 4 |
| 7.3 | No implementation before two valid approvals; no incident SLA on changes | `test_changes.py`: Scheduled and Implementing refused without two approvals; changes have no SLA fields and are excluded from SLA reports | 4 |
| 7.4 | Material edits invalidate approvals (D4) | `test_changes.py`: each material field → round invalidated, back to Draft; a non-material edit keeps the approvals | 4 |
| 8.1 | Two configured approvers per team (G); eligibility (D6) | `test_approvals.py`: config refused for the same person twice, non-members, disabled users and admins; a user can own several teams | 4 |
| 8.2 | Snapshot at submission; refuse if an owner is missing, ineligible or the requester | `test_approvals.py`: each refusal case; later team or owner edits don't change an open round | 4 |
| 8.3 | Both must approve; either rejection blocks; only the assigned pending approver; comment required on reject | `test_approvals.py`: wrong user → 403/404; self-approval impossible; reject without a comment → 400 | 4 |
| 8.4 | Atomic, unique per owner per round, concurrent and double-click safe | `test_approvals.py`: two threads approve the same decision → one succeeds; concurrent approve and reject → consistent final state; unique constraint | 4 |
| 8.5 | Unavailable owner → audited reassignment, no bypass | `test_approvals.py`: admin reassigns a pending slot (audited); can't approve on behalf; reassignment to an ineligible user refused | 4 |
| 8.6 | Notifications and full audit | `test_approvals.py`: owners notified at submission; requester on each decision; `change.*` and `approval.*` audit rows with round and approver | 4 |
| 9.1 | Admin dashboard (I): live figures, open/closed overview, PostgreSQL/AD/Blob health | `test_admin.py` (updated): figures match the database; health widget statuses; no configuration counts on the dashboard | 4 |
| 9.2 | Admin navigation as specified | `test_admin.py`: every navigation entry renders for an admin and is 403 for an agent | 1–4 |
| 9.3 | Discovery before first sign-in; objectGUID; attribute updates; just-in-time sign-in kept | `test_directory_sync.py` (stand-in DC): never-signed-in users are created with the correct role; renamed user keeps the same row; JIT sign-in still works | 3 |
| 9.4 | Deactivation only after a complete successful scan; failed or partial scans change nothing | `test_directory_sync.py`: DC unreachable or interrupted mid-scan → **no** user disabled, run recorded as failed; removed or disabled user disabled only after a complete scan; history kept, sessions revoked | 3 |
| 9.5 | Paging; nested groups consistent with sign-in | `test_directory_sync.py`: more than one page of users (small page size against the stand-in DC); nested member discovered, as at sign-in | 3 |
| 9.6 | Automatic sync in internal mode only; DB lock across workers; manual sync shares it | `test_directory_sync.py`: employee mode never schedules; two concurrent runs → one runs, the other reports *already running*; interval honoured; run history page | 3 |
| 10.1 | Additive migrations; grants; run once | `test_migrations.py`: 0003–0005 on a populated 0002 database; models match migrations; sequences usable by `sdl_app`; `sdl_app` still can't delete or rewrite history | 2–4 |
| 10.2 | Telemetry role names; noindex and robots.txt | `test_app_mode.py`: `X-Robots-Tag` on responses; `/robots.txt`; telemetry resource role name per mode (unit) | 1 |
| 10.3 | Bicep: parameterised, existing references, both sites, identities, VNet, endpoint, DNS, roles, secure settings | `bicep build` passes (if the Bicep CLI can be installed in the sandbox; otherwise stated) + `test_infra.py`: no secrets or keys in `infra/`, every name parameterised | 5 |
| 10.4 | GitHub-ready repo, no secrets | `test_deploy_package.py` extended: repo and package scans for secrets, keys and connection strings | 5 |
| 11.4 | Both apps start; readiness; PostgreSQL, Blob, telemetry | Sandbox rehearsal: one package started twice (employee and internal, production settings) against PostgreSQL 18, the stand-in DC and Azurite. **Live:** acceptance checklist (public employee sign-in; private app unreachable externally; IT and admin sign-in from the VMware LAN; privileged credentials refused on the public app; employee refused on the private app) | 6 |

**Evidence labels:**
- **Sandbox:** automated tests, stand-in DC, Azurite, local PostgreSQL.
- **Live:** your Azure resources, which I can't access.
- Every report will keep the two apart.

## 5. Out of scope (as per the spec)

Entra human SSO, MFA, Intune, CAB, CMDB, a full service catalogue, email notifications, new compute, databases, gateways or paid services, and any live Azure action.

## 4a. Mapping status (kept up to date)

| # | Status | Evidence (sandbox) |
|---|---|---|
| 2.1 | ✅ V2-1 | `test_app_mode.py::test_production_refuses_missing_app_mode`, `test_unknown_app_mode_is_refused`, `test_create_app_rejects_unknown_mode`; `test_rbac.py::test_each_site_mounts_only_its_own_consoles`, `test_other_sites_routes_do_not_exist` |
| 3.1 | ✅ V2-1 | `test_rbac.py::test_dev_user_on_the_wrong_site_gets_no_session`; `test_ad_auth.py::test_ad_user_on_the_wrong_site_gets_no_session` (stand-in DC) |
| 3.2 | ✅ V2-1 (sign-in, open sessions) + V2-3 (sync) | `test_rbac.py::test_two_roles_are_a_conflict_not_extra_privilege`; `test_ad_auth.py::test_user_in_two_sdl_groups_is_refused_and_audited`; `test_directory_sync.py::test_conflicting_sdl_memberships_are_reported_and_refused` |
| 3.3 | ✅ V2-1 (oversight, no team/engineer) + V2-4 (no approval rights) | `test_rbac.py::test_admin_is_not_an_agent`, `test_admin_has_read_only_oversight_of_tickets`; `test_tickets.py::test_only_staff_can_join_teams`; `test_changes.py::test_admin_has_read_only_oversight`, `test_only_the_assigned_pending_approver_decides` (admin 403), `test_admin_configuration_validation` (admin can't be an approver) |
| 3.4 | ✅ V2-1 (routes, roles) + V2-2 (team scope) | `test_rbac.py::test_anonymous_route_matrix`, `test_signed_in_route_matrix`; `test_it_workspace.py::test_out_of_scope_tickets_are_invisible_everywhere` (direct URL, search in every queue, dashboard, download, update, post, upload), `test_internal_notes_never_reach_requesters_or_notifications`; `test_tickets.py::test_employee_cannot_forge_fields` |
| 3.5 | ✅ V2-1 | `test_sessions.py::test_session_cookie_per_site`, `test_cookie_from_one_site_is_useless_on_the_other`, `test_secure_cookie_in_production`, existing expiry/CSRF/revocation tests |
| 3.6 | ✅ V2-1 | `test_app_mode.py::test_forwarded_headers_never_grant_access` |
| 10.2 | ✅ V2-1 | `test_app_mode.py::test_noindex_header_and_robots_txt`, `test_telemetry_role_name_per_app` |
| C4 budget | ✅ V2-1 | `test_app_mode.py::test_readiness_probe_never_opens_an_extra_connection`; V2_CHANGES.md table |
| 4.1 | ✅ V2-2 | `test_numbering.py` (5): per-type format, independent sequences, no reuse after rollback (gaps allowed, as agreed), duplicate refused, **16 concurrent creations across both sites**, sequences usable by `sdl_app` |
| 4.2 | ✅ V2-2 | `test_migrations.py::test_0003_preserves_a_populated_0002_database` (legacy INC-numbered request, impact/urgency, comments, attachments, history, users, memberships unchanged; INC continues above legacy); demo database 0002 → 0003 with all records kept |
| 4.3 | ✅ V2-2 | `test_it_workspace.py::test_it_logs_an_incident_on_behalf_of_an_employee`, `test_it_logs_a_request_for_itself_by_email`, `test_form_c_validation` (7 cases) |
| 5.1 | ✅ V2-2 | `test_forms_v2.py::test_incident_form_a_fields`, `test_request_form_b_fields`, `test_required_by_date`, `test_category_kind_must_match_the_form`; `test_tickets.py::test_service_request_and_validation` |
| 5.2 | ✅ V2-2 | `test_forms_v2.py::test_sla_follows_the_chosen_priority`, `test_priority_is_required_and_validated` (4 cases); `test_tickets.py::test_employee_cannot_forge_fields`, `test_priority_and_category_are_read_only_for_engineers` |
| 5.3 | ✅ V2-2 | existing portal tests (`test_tickets.py` lifecycle, cancel, reopen; `test_attachments.py`) adapted to forms A/B |
| 6.1 | ✅ V2-2 (INC, REQ) + V2-4 (CHG, navigation) | `test_it_workspace.py::test_it_workspace_navigation`, `test_it_form_c_fields`, `test_employees_and_admins_cannot_use_form_c` |
| 6.2 | ✅ V2-2 | `test_tickets.py::test_priority_and_category_are_read_only_for_engineers`, `test_invalid_transitions_are_refused`, `test_engineer_must_be_in_the_assignment_group`, `test_on_hold_requires_reason_and_cancel_by_requester`, `test_requester_cannot_reopen_closed_or_change_others`, lifecycle (resolution code + notes) |
| 6.3 | ✅ V2-2 | `test_it_workspace.py::test_update_ignores_message_fields_and_post_ignores_ticket_fields`, `test_engineer_page_has_separate_update_and_post_forms`; `test_tickets.py::test_concurrent_agent_edits_do_not_lose_updates` (a Post never conflicts) |
| 6.4 | ✅ V2-2 | `test_it_workspace.py::test_internal_notes_never_reach_requesters_or_notifications`, `test_internal_notes_are_not_in_the_admin_csv_export`, `test_it_requester_outside_the_owning_team` (IT requester sees no work notes) |
| 6.5 / C1 | ✅ V2-2 | `test_it_workspace.py::test_out_of_scope_tickets_are_invisible_everywhere`, `test_unassigned_queue_is_scoped_and_unrouted_tickets_are_shared`, `test_transfer_moves_operational_access_to_the_new_team`, `test_it_requester_outside_the_owning_team`, `test_creator_on_behalf_keeps_requester_capacity_but_not_requester_actions`; `test_tickets.py::test_removing_team_member_returns_tickets_to_queue`; `test_admin.py::test_member_removal_preserves_closed_history` |
| D3 request types | ✅ V2-2 | `test_forms_v2.py::test_admin_configures_request_types`; migration test checks the five seeded request types |
| 10.1 | ✅ 0003–0005 | `test_migrations.py` (10): head 0005, models match, three sequences, populated-0002 → 0003, populated-0003 → 0004 and **populated-0002 → 0005 full path** (`test_full_upgrade_path_0002_to_head_preserves_every_record`), `sdl_app` can't rewrite history or sync runs; `test_db_security.py` append-only incl. `directory_sync_runs` |
| 9.3 | ✅ V2-3 | `test_directory_sync.py::test_discovers_users_before_first_sign_in` (JIT sign-in afterwards links to the same row), `test_all_three_groups_nested_members_and_disabled_accounts`, `test_object_guid_is_the_stable_identity_and_attributes_follow_ad` |
| 9.4 | ✅ V2-3 | `test_directory_sync.py::test_unreachable_directory_changes_nothing`, `test_bad_certificate_changes_nothing`, `test_interrupted_scan_changes_nothing`, `test_missing_group_fails_without_disabling`, `test_guard_blocks_and_confirmation_applies`, `test_disabled_account_is_disabled_and_history_is_kept`, `test_removed_group_membership_removes_the_role_only`, `test_deleted_account_is_disabled_only_when_ad_confirms_it` |
| 9.5 | ✅ V2-3 | `test_directory_sync.py::test_paging_reads_every_page` (page size 2), nested member in `test_all_three_groups_nested_members_and_disabled_accounts` (same in-chain rule as `test_ad_auth.py` sign-in) |
| 9.6 | ✅ V2-3 | `test_directory_sync.py::test_scheduler_runs_only_on_the_internal_app`, `test_only_one_sync_runs_at_a_time`, `test_concurrent_runs_from_two_workers`, `test_automatic_run_respects_the_interval`, `test_automatic_run_when_due`, `test_directory_synchronization_page_and_sync_now`, `test_sync_settings_are_validated_and_audited`, `test_agents_and_employees_cannot_reach_sync`; Gunicorn 2-worker rehearsal (one run) |
| 9.2 | ✅ V2-3 + V2-4 | admin navigation as specified (incl. *Change Approval Owners*, *All Changes*); `test_rbac.py` route matrices; `test_changes.py::test_admin_configuration_validation`; `test_directory_sync.py::test_directory_synchronization_page_and_sync_now` |
| 9.1 | ✅ V2-4 (+ your dashboard requirement) | `test_dashboards.py::test_admin_dashboard_has_six_real_kpis_and_no_clutter`, `test_it_dashboard_four_kpis_inside_scope`, `test_employee_portal_two_actions_three_metrics`, `test_blob_indicator_uses_the_app_store_and_is_cached` |
| 7.1 | ✅ V2-4 | `test_changes.py::test_change_form_and_access`, `test_create_draft_with_chg_number_and_no_sla`, `test_required_fields` (11 cases), `test_planned_end_must_be_after_start` |
| 7.2 | ✅ V2-4 | `test_changes.py::test_full_lifecycle`, `test_rejection_needs_a_reason_and_resubmission_starts_a_new_round`, `test_resubmitting_a_rejected_change_directly`, `test_cancel_needs_a_reason_and_closes_the_round` |
| 7.3 | ✅ V2-4 | `test_changes.py::test_full_lifecycle` (schedule refused with one approval), `test_material_edit_invalidates_approvals`; `test_changes_are_excluded_from_incident_queues_reports_and_sla` |
| 7.4 | ✅ V2-4 | `test_changes.py::test_material_edit_invalidates_approvals` (3 stages), `test_unchanged_save_keeps_approvals`, `test_no_material_edits_after_implementation_starts` |
| 8.1 | ✅ V2-4 | `test_changes.py::test_admin_configuration_validation` (same person, non-member, admin, missing; audit) |
| 8.2 | ✅ V2-4 | `test_changes.py::test_submit_needs_a_configuration`, `test_submit_snapshots_two_approvers_and_notifies_them`, `test_requester_or_submitter_can_not_be_an_approver`, `test_configuration_changes_do_not_touch_an_open_round`, `test_disabled_or_conflicting_approver_can_not_approve` (submission refused) |
| 8.3 | ✅ V2-4 | `test_changes.py::test_only_the_assigned_pending_approver_decides`, `test_old_round_decisions_are_refused`, `test_rejection_needs_a_reason_and_resubmission_starts_a_new_round` |
| 8.4 | ✅ V2-4 | `test_changes.py::test_both_approvers_at_the_same_time`, `test_double_click_and_duplicate_submission`, `test_stale_forms_are_refused`; partial unique indexes in migration 0005 |
| 8.5 | ✅ V2-4 | `test_changes.py::test_removed_team_member_can_not_approve_and_admin_reassigns`, `test_disabled_or_conflicting_approver_can_not_approve` |
| 8.6 | ✅ V2-4 | notifications and `change.*` / `approval.*` audit checked in `test_submit_snapshots_two_approvers_and_notifies_them`, `test_full_lifecycle`, `test_rejection_needs_a_reason_and_resubmission_starts_a_new_round`, `test_material_edit_invalidates_approvals`, `test_pending_approvals_and_history_pages` |
| 6.4 / 3.4 (changes) | ✅ V2-4 | `test_changes.py::test_scope_and_work_notes` (404 outside scope, work notes team-only, never in notifications), `test_attachments_on_changes` |
| C4 budget (sync) | ✅ V2-3 | sync thread uses the worker's pool (13 ≤ 15 unchanged); rehearsal: 4 `sdl_app` connections with 2 workers + scheduler |
| SLA correction | ✅ (after V2-2 review) | `test_it_workspace.py::test_first_response_is_the_first_public_engineer_reply`, `test_requester_capacity_and_out_of_scope_posts_never_count_as_a_response`, `test_historical_first_response_is_preserved` |
| 3.5 / sessions (final) | ✅ final | `test_final_regression.py` (concurrent users, multi-device, both apps in one profile, logout isolation, per-user disable); rehearsal cookie flags |
| 10.3 Bicep | ➖ moved to the project owner (2 Dec 2026) | not part of this delivery |
| 10.4 GitHub-ready repo | ➖ publishing moved to the project owner; packages scanned for secrets | `test_deploy_package.py`; final package scans (FINAL_REGRESSION_REPORT.md) |
| 11.4 Both apps start; readiness; PostgreSQL, Blob, telemetry | ✅ sandbox rehearsal | FINAL_REGRESSION_REPORT.md §2: one package as two apps, 2 workers each, production settings, 0002→0005 upgrade of V1 data, 30/30 checks, peak 12 connections, telemetry role names. **Live:** AZURE_DEPLOYMENT.md Part N |
