# Testing ServiceDesk Lite

There are two kinds of AD testing. They prove different things, so keep them separate.

| | **Simulated AD** (automated) | **Real DC01** (manual, at integration) |
|---|---|---|
| Directory | Stand-in Samba 4.25 AD DC for `cryptiq.internal` in Docker (`scripts/dev/samba_test_dc.sh`) | DC01 `dc01.cryptiq.internal:636` over the site-to-site VPN |
| Certificate | Issued by a throwaway **TEST** CA | Issued by **CRYPTIQ-Root-CA** |
| Proves | The application logic: LDAPS validation on the bind connection, UPN/NetBIOS/sAMAccountName sign-in, objectGUID identity, nested groups, role mapping, denials, auditing, throttling, revocation, Sync from AD | Your DC's certificate chain and name, firewall and VPN path, real accounts and groups, the service account's permissions |
| Status | **Passing (27 tests)** | **Not yet run.** This sandbox can't reach DC01. |

## 1. Automated tests

Requirements: Python 3.12, PostgreSQL 16–18 (an account that can create databases and roles), and Docker for the simulated AD tests. You don't have to install anything now; these instructions are for when you do.

```bash
python -m pip install -r requirements-dev.txt
export TEST_ADMIN_DATABASE_URL="postgresql+psycopg://postgres:<password>@localhost:5432/postgres"
scripts/dev/samba_test_dc.sh            # optional: starts the stand-in DC (Linux/macOS/WSL2 + Docker)
echo "127.0.0.1 dc01.cryptiq.internal" | sudo tee -a /etc/hosts   # once, for the stand-in DC only
python -m pytest -q
```

- Without the stand-in DC, the 27 simulated-AD tests are **skipped** and everything else runs.
- Without PostgreSQL, only the database-free tests run.

Results in this environment (Phase 6, final):

| Run | Result |
|---|---|
| PostgreSQL 18.7 over verify-full TLS, non-superuser admin, stand-in DC and Azurite running | **238 passed** |
| The same, in reversed file order | **238 passed** |
| PostgreSQL 16 (TLS `require`) | 236 passed, 2 skipped (the two production-mode tests need verify-full) |
| Azurite stopped | 230 passed, 8 skipped (the Azurite tests) |

## 2. Real DC01 checks (at integration time; don't deploy until you're ready)

These need a machine inside the Azure VNet. After deployment that's the App Service **SSH console**, because your laptop isn't on the VNet. Before deployment, step 2.1 checks the DC side on its own.

### 2.1 Today, on DC01 only (no application)
Follow **AD_SERVICE_ACCOUNT.md § 6 (LDP)** for `svc-servicedesk`, then repeat the bind for `ali.khan`, `bilal.it` and `admin.it`. Use *Simple bind* with their UPNs. Each must report *Authenticated as*. If you get error **773**, untick *User must change password at next logon* for that user.

### 2.2 After deployment, from the App Service SSH console
```bash
python -m app.cli check ldap          # CRYPTIQ-Root-CA chain + dc01.cryptiq.internal name, TLS version, DC cert expiry
python -m app.cli check directory     # service account bind over LDAPS + the three SDL groups exist
python -m app.cli check-login ali.khan     # prompts for the password; shows objectGUID, groups, roles
python -m app.cli check-login bilal.it
python -m app.cli check-login admin.it@cryptiq.internal
python -m app.cli check-login sara.ahmed
```
`check-login` is read-only: it creates no session and changes no data. Record each user's objectGUID and roles:

| User | Expected roles |
|---|---|
| ali.khan, sara.ahmed | employee |
| bilal.it | agent |
| admin.it | admin |

### 2.3 In the browser (production settings: `AUTH_MODE=ldap`, `ALLOW_DEV_LOGIN=false`)
1. Open the site. The sign-in page shows **only** user name and password, with no development option.
2. Sign in as each test user and confirm the landing console: Ali → `/portal`, Bilal → `/agent`, Admin → `/admin`.
3. As **ali.khan**, open `/agent` and `/admin` → *Access denied* (403).
4. Wrong password → *Incorrect username or password*. As admin, check **Admin → Audit Log**: `login.failure` with reason `bad_credentials` and no password anywhere.
5. **Revocation:**
   - Sign in as ali.khan in one browser and as admin.it in another (or a private window).
   - On DC01, ADUC → right-click **ali.khan → Disable Account**.
   - As admin: **Admin → Users → Sync from AD**. Ali's next click returns to the sign-in page. The audit log shows `session.revoked`, and Ali's account history shows `enabled True → False (ad_sync)`.
   - Re-enable Ali.
6. **Role removal:** remove bilal.it from **SDL-Agents**, then wait 15 minutes or run Sync from AD. Bilal loses the agent workspace. Add him back afterwards.
7. **Identity:** in ADUC rename a test user's logon name, then sign in with the new name. **Admin → Users** shows the same record (same objectGUID) with a `username` change in its history.

## 3. What the simulated suite covers

| Requirement | Tests |
|---|---|
| LDAPS validation applies to the **authenticated** connection | `test_credentials_are_sent_only_on_the_verified_connection`: the bind happens on the same connection object whose socket was verified for `dc01.cryptiq.internal` |
| Untrusted CA / wrong host name → no bind, no fallback | `test_bad_certificate_means_no_bind_and_no_fallback`: uses your real CRYPTIQ-Root-CA against the TEST-CA DC, and `dc02` as the name; zero binds |
| No unencrypted LDAP | `test_plain_ldap_is_refused_not_downgraded` (the DC refuses: *Transport encryption required*), config tests refuse `LDAP_TLS_MODE=none` in production, `test_plain_socket_is_refused_before_bind` |
| Dev login impossible in production | config tests, `test_dev_login_refused_when_disabled`, `test_production_configuration_signs_in_over_ldaps` |
| objectGUID identity | `test_object_guid_is_the_identity` (rename in AD → same user row) |
| Group mapping incl. nested | `test_ad_users_sign_in_with_mapped_roles` (`nested.agent` via IT-Network-Team ⊂ SDL-Agents) |
| Backend authorization | `test_rbac.py` (403 + `permission.denied` audit; 404 for others' tickets; POSTs refused) |
| Internal notes isolation | `test_internal_notes_never_reach_the_requester` |
| Login auditing, no secrets | `test_wrong_password_is_generic_and_audited` (password absent from logs and audit rows) |
| Revocation | `test_sessions.py`, `test_disabled_in_ad_loses_session_at_revalidation`, `test_group_removal_revokes_role_at_revalidation`, `test_admin_sync_from_ad_revokes_immediately` |
| Empty password / injection | `test_empty_password_never_contacts_directory`, `test_filter_injection_rejected_before_directory` |
| Lifecycle definitions | `test_workflow.py` (transition table identical to the approved plan) |

## 4. Phase 3 ticket workflow

**Automated** (`tests/test_tickets.py`, through the real web routes):
- **Creation:** creating incidents and requests, priority from Impact × Urgency, SLA dates, category routing to a group.
- **Full lifecycle:** New → Assigned → In Progress → Resolved → Reopened → In Progress → Resolved → Closed. The test checks every history row, the actors and request IDs, and the notifications.
- **Transitions:** invalid ones are refused, and requester rules are enforced (cancel, confirm, reopen only when Resolved).
- **Assignment:** the engineer must be in the group, non-staff can't be assigned, changing group clears the engineer, and "Assign to me" uses the agent's team.
- **Isolation:** internal work notes never reach the requester, and forged form fields are ignored.
- **Concurrency:** two agents on the same ticket means the second gets a conflict and nothing of theirs is saved.
- **Lists:** search, sort and filter.
- **Teams:** removing a member returns their tickets to the group queue, with history.

**Manual demo** (development sign-in locally, or AD users in Azure):
1. As **Ali** (employee): **Report an Incident** → category *Network / VPN*, "My team", "I cannot work at all" → priority shows **2 - High** → Submit.
2. As **Bilal** (agent): **Unassigned Queue** → open the ticket → *Assigned to* = Bilal IT → *State* → In Progress → type a reply and a work note → **Update**.
3. As **Ali**: the reply is visible and the work note isn't.
4. As **Bilal**: *State* → Resolved without a resolution → the error is shown. Then add a code and notes → **Update**.
5. As **Ali**: the resolution is shown. **Reopen** with a reason (or **Confirm fixed & close**).
6. As **Bilal**: resolve again. As **Ali**: **Confirm fixed & close**.
7. As **Bilal**: the activity stream shows every field change, comment and work note.

With **real AD users**, an administrator must first add `bilal.it` to a team under *Admin → Teams & members*. Development users are already members.

## 5. Phase 4 attachments and Blob Storage

There are three kinds of Blob testing. They prove different things, so keep them separate.

| | **In-memory store** (automated) | **Azurite: SIMULATED Blob Storage** (automated) | **Your `stsdlprod01`** (manual, after deployment) |
|---|---|---|---|
| What | `MemoryStore` in `tests/conftest.py` replaces the Blob client | Microsoft's official storage emulator, **Azurite 3.35**, over HTTPS (TEST CA) with bearer-token auth (`--oauth basic`) and the real Azure SDK code | The real account, container and managed identity |
| Proves | Web routes, permissions, validation, metadata, history and notifications; failure handling (storage down, DB commit fails → blob removed, blob missing); UI messages; size cap; CLI | The SDK calls the app makes: token auth (no keys), wrong-audience token refused, `overwrite=False`, private container (anonymous list and direct URL refused), missing container, unreachable storage, end-to-end web upload/download, `check storage` | The role assignment, the identity, network rules, the real container's access level |
| Tests | `tests/test_attachments.py` (**35**) | `tests/test_blob_azurite.py` (**8**, marker `needs_blob`) | `python -m app.cli check storage` + STORAGE_SETUP.md § 5 |
| Status | **Passing** | **Passing** | **Not yet run.** This work doesn't deploy or touch Azure. |

### Running the Azurite tests
```bash
npm install azurite@3.35.0
# HTTPS certificate for 127.0.0.1 from a throwaway CA (any method; openssl shown)
openssl req -x509 -newkey rsa:2048 -nodes -keyout ca.key -out ca.crt -days 30 -subj "/CN=TEST Blob CA" -addext "basicConstraints=critical,CA:TRUE"
openssl req -newkey rsa:2048 -nodes -keyout server.key -out server.csr -subj "/CN=127.0.0.1"
printf "subjectAltName=IP:127.0.0.1\n" > ext.cnf
openssl x509 -req -in server.csr -CA ca.crt -CAkey ca.key -CAcreateserial -out server.crt -days 30 -extfile ext.cnf
npx azurite-blob --blobHost 127.0.0.1 --blobPort 10000 --cert server.crt --key server.key --oauth basic --location ./azurite-data
export TEST_AZURITE_CA=$PWD/ca.crt     # default: /tmp/claude-0/azurite/tls/ca.crt
python -m pytest -q tests/test_blob_azurite.py
```
Without Azurite these 8 tests are **skipped**; everything else still runs.

### What the attachment tests cover

| Requirement | Tests |
|---|---|
| Employee attaches when creating a ticket, and later on own tickets | `test_new_ticket_with_attachments`, `test_employee_upload_and_download_own_ticket` |
| Agents upload and download on any ticket | `test_agent_upload_and_download` |
| Files in Blob Storage, metadata and path in PostgreSQL | `test_employee_upload_and_download_own_ticket` (blob bytes, row, SHA-256, path), `test_web_upload_and_download_through_azurite` |
| Name, size, uploader, timestamp shown | `test_employee_upload_and_download_own_ticket`, `test_agent_upload_and_download` |
| Size and type validation | `test_allowed_files_pass`, `test_bad_files_rejected` (incl. renamed `.exe`, HTML, SVG), `test_size_limit_follows_max_upload_mb`, `test_too_many_files_at_once`, `test_oversized_request_is_refused_before_parsing` |
| Employees can't reach others' attachments | `test_employees_cannot_reach_other_employees_attachments` (404 + audit; upload refused) |
| Container private | `test_container_is_private`, `test_check_storage_diagnostics` |
| Friendly errors | `test_storage_outage_leaves_no_broken_records`, `test_missing_blob_gives_friendly_404`, `test_closed_ticket_is_read_only_for_files` |
| No broken records | `test_storage_outage_leaves_no_broken_records`, `test_database_failure_after_upload_removes_the_blob`, `test_web_upload_with_storage_down_saves_nothing`, `test_cli_reports_orphans_and_missing_blobs` |
| Token auth, no keys | `test_round_trip_uses_tokens_not_keys`, `test_wrong_token_audience_is_refused` |
| Names escaped | `test_file_names_are_escaped_in_pages`, `test_filenames_are_cleaned` |

### Manual demo (development sign-in locally, or AD users in Azure)
1. As **Ali**: **Report an Incident**, choose a screenshot under *Attachments*, then **Submit**. You should see *Attached …*, with the file in the Attachments panel.
2. In the panel, choose an `.exe`. The red message appears at once and nothing is sent.
3. As **Bilal**: open the ticket, download the screenshot, and upload a PDF.
4. As **Ali**: the PDF is listed and the activity stream shows "Attachment added". Download it.
5. As **Sara**: open Ali's download link. You get **404**.

## 6. Phase 5 administration and reporting

**Automated** (`tests/test_admin.py`, 11 tests through the web routes, plus 1 migration test):

| Requirement | Test |
|---|---|
| Every admin page renders; employees and agents get 403 on pages and POSTs; CSRF required | `test_admin_pages_render_and_are_admin_only` |
| Create, rename and re-describe groups; duplicate or empty names refused; deactivation blocked while tickets are unclosed; inactive groups hidden from new work but kept on old tickets; audited old → new | `test_create_edit_and_deactivate_team` |
| The default group of an active category can't be deactivated | `test_default_group_of_active_category_cannot_be_deactivated` |
| Removing a member: open tickets back to the queue, **closed and resolved keep the engineer**, former member listed, reopen returns to the queue, re-adding reuses the row | `test_member_removal_preserves_closed_history` |
| Categories: create, edit, routing of new tickets, history preserved, inactive hidden or refused, still selectable on old tickets | `test_category_lifecycle`, `test_category_default_must_be_active_team` |
| SLA edits: validation, new tickets use new targets, existing due dates unchanged, inactive policy gives no due dates, audited | `test_sla_policy_edit` |
| Role ↔ AD group mapping: change, audit, duplicates and DN/LDAP special characters refused, only 3 roles | `test_role_mapping_edit` |
| Account history and ticket field-change search; `admin.*` audit filter | `test_account_and_ticket_history_search` |
| Report figures match the database; overdue and assignee filters; CSV export (formula cells neutralised, audited, admin only) | `test_reports_and_overdue` |
| User search and department filter; profile shows groups and tickets | `test_users_filters_and_profile` |
| Migration 0001 → 0002 on a database holding data: existing members stay active | `test_migrations.py::test_0002_upgrade_keeps_existing_memberships_active` |

**Manual demo** (as Admin):
1. **Teams & Members** → create *Desktop Support* → add Bilal.
2. **Categories** → create *Mobile Devices* with default group *Desktop Support*.
3. As Ali, report a *Mobile Devices* incident. It's routed to Desktop Support.
4. **SLA Policies** → change P4's resolution target and **Save**. The success message says existing due dates aren't recalculated.
5. **Reports** → click *Overdue*, a priority bar, a group or an engineer's open count. Each opens the matching ticket list.
6. **Teams** → Network Operations → untick *Active* → **Update**. It's refused with the number of unclosed tickets.
7. **Audit Log → Administrative Changes** shows every step above with old → new values.

## 7. Phase 6 deployment rehearsal (sandbox, not Azure)

| Check | Result |
|---|---|
| `scripts/make_deploy_zip.py` package: files at the root, no `.env`, tests or keys (`tests/test_deploy_package.py`) | Passed |
| Package installed into a **fresh** Python 3.12 venv from `requirements.txt` (as App Service does) | Passed |
| Exact startup command, `ENVIRONMENT=production`, placeholder `DATABASE_URL` | Started; `/health/live` 200, `/health/ready` 503, sign-in page shows only user name and password |
| Same, real PostgreSQL 18 (verify-full) + stand-in DC (LDAPS) + service account | `/health/ready` 200; `python -m app.cli check`: database, LDAPS, service account **pass**; storage **fail** as expected (the managed identity exists only in Azure) |
| Over HTTPS: development sign-in attempt | Refused (401) |
| Over HTTPS: AD sign-in as admin.it (UPN), bilal.it, CRYPTIQ\ali.khan, sara.ahmed | Each lands on the right console; Ali gets 403 on `/agent` and `/admin` |
| Admin adds bilal.it to Service Desk → Ali raises → Bilal assigns, changes priority and state, reply + work note, resolves → Ali closes | All steps succeed; Ali sees the reply, not the work note; Sara gets 404 on Ali's ticket |
| Ticket history, reports, Sync from AD (service account) | Work (`4 checked`) |
| Read-only database check (AZURE_DEPLOYMENT.md Part I, item 13) | Prints tickets, history, comments, attachments, AD users, audit events |

**Not tested (requires your Azure):** App Service build and runtime, Key Vault references, VNet access to `psql-sdl-prod-019`, DC01 over the VPN with CRYPTIQ-Root-CA, managed identity to `stsdlprod01`, Application Insights ingestion, private endpoint and DNS. These are proven by AZURE_DEPLOYMENT.md Steps 17, 20 and Part I.
