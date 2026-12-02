# ServiceDesk Lite V2: Azure upgrade guide (existing environment)

**One sequential guide** for upgrading the running V1 deployment to V2 in the **existing** Azure environment. Work from top to bottom and tick each step. Nothing here creates Azure infrastructure: the internal web app, its managed identity, Key Vault and Blob permissions, the separate session secret, VNet integration, the private endpoint and the Azure/on-premises DNS records already exist and are only **verified**.

**Evidence labels used in this guide**
- **Sandbox-verified:** rehearsed with the same deployment package (two apps under Gunicorn, PostgreSQL 18 `verify-full`, LDAPS with certificate verification against a stand-in DC, Blob Storage via a managed-identity code path, Application Insights exporter). See `docs/FINAL_REGRESSION_REPORT.md`.
- **Live-only:** can only be confirmed by you in Azure / on DC01. Marked **(live)**.

| | |
|---|---|
| Resource group / region | `sdl-rg-01` / West US 3 |
| App Service plan | `asp-sdl-prod-1` (Linux, B1) |
| Public web app (employees) | `app-sdl-prod-1` → `APP_MODE=employee` |
| Internal web app (IT staff, admins) | `app-sdl-internal-01` → `APP_MODE=internal`, private endpoint `pe-sdl-internal-01` (10.10.1.5), public network access disabled |
| Runtime | Python 3.12, two Gunicorn workers per app |
| PostgreSQL | `psql-sdl-prod-019`, database `servicedesk`, current revision **0002** → target **0005** |
| Key Vault | `kv-sdl-prod-01`: `session-secret`, `session-secret-internal`, `database-url`, `ldap-ca-cert`, `ldap-bind-password` |
| Storage | `stsdlprod01`, private container `attachments` (managed identities, no keys) |
| Directory | `dc01.cryptiq.internal`, LDAPS 636, read-only account `svc-servicedesk` |
| Package | `servicedesk-lite-v2-deploy.zip` (**one** package for **both** apps; files at the ZIP root) |

**The upgrade in one picture**

```
1 checks ─▶ 2 preserve V1 ─▶ 3 deploy V2 to the INTERNAL app (private, not yet used)
   ─▶ 4 write freeze on the PUBLIC app (access restriction; the app keeps running)
   ─▶ 5 backup / restore point ─▶ 6 migrate 0002→0005 ONCE from the internal app's SSH console
   ─▶ 7 deploy V2 to the PUBLIC app ─▶ 8 verify (scheduler OFF) ─▶ 9 directory sync + teams + approvers
   ─▶ 10 lift the write freeze ─▶ 11 acceptance ─▶ 12 turn the scheduler ON
```

Why this order: an App Service app that is **stopped** has no SSH console and no deployment (SCM) endpoint, so the write freeze is done with an **access restriction** instead of stopping the app. The internal app (private, unused until cut-over) runs the migration, and the internal app is **never** made public.

Plan a maintenance window of about **60 minutes** in which employees can't use the portal (steps 4–10).

---

## Part A: Pre-deployment checks (read-only)

### Step A1: What you need on your admin PC
- An **on-premises PC on the VMware LAN / VPN** that uses DC01 for DNS. The internal app and its SCM site are reachable **only** from there.
- **Azure CLI** (`winget install -e --id Microsoft.AzureCLI`), signed in with `az login` as an account with *Contributor* (or *Website Contributor*) on both web apps and *Contributor* on the PostgreSQL server.
- `servicedesk-lite-v2-deploy.zip` and the **V1** package `servicedesk-lite-deploy.zip` (rollback).
- The `sdl_migrator` password (password manager). The `sdl_app` password is already in the `database-url` secret and is **not** needed.

### Step A2: Confirm the live database revision is 0002 (live)
Portal → **app-sdl-prod-1 → Development Tools → SSH → Go**, then:
```bash
cd /home/site/wwwroot; [ -d antenv ] || cd "$(dirname "$(ls -d /tmp/*/antenv | head -1)")"; source antenv/bin/activate
python -m app.cli check database
```
Expected: `PASS  database: schema migrations  - revision 0002`. If it shows anything else, **stop** and compare with `V2_CHANGES.md`.

### Step A3: Check AD for accounts in more than one SDL group (live, DC01)
V2 refuses sign-in for anyone in several of SDL-Employees, SDL-Agents and SDL-Admins. On DC01 (PowerShell as a domain admin, read-only):
```powershell
$g = 'SDL-Employees','SDL-Agents','SDL-Admins'
$m = foreach ($x in $g) { Get-ADGroupMember $x -Recursive | Select-Object @{n='User';e={$_.SamAccountName}}, @{n='Group';e={$x}} }
$m | Group-Object User | Where-Object Count -gt 1 | ForEach-Object { "$($_.Name): $($_.Group.Group -join ', ')" }
```
No output = no conflicts. Fix any listed account in ADUC before continuing.

### Step A4: Verify the existing internal app configuration (no changes)

| Check | Where | Expected |
|---|---|---|
| Runtime | **app-sdl-internal-01 → Settings → Configuration → General settings** | Python 3.12; SCM and FTP basic auth **Off**; HTTPS Only **On** |
| Plan | Overview | `asp-sdl-prod-1` (same B1 plan as the public app) |
| Managed identity | **Settings → Identity → System assigned** | **On**, with its own object ID (different from `app-sdl-prod-1`) |
| Key Vault access | **kv-sdl-prod-01 → Access control (IAM) → Role assignments** | `app-sdl-internal-01` has **Key Vault Secrets User** |
| Blob access | **stsdlprod01 → Containers → attachments → Access control (IAM)** (or the account) | `app-sdl-internal-01` has **Storage Blob Data Contributor** |
| VNet integration | **Settings → Networking → Outbound → Virtual network integration** | `vnet-sdl-prod-1` / `snet-appsvc` (same as the public app) |
| Inbound | **Networking → Inbound** | Public network access **Disabled**; private endpoint **pe-sdl-internal-01** approved, IP **10.10.1.5** |
| Public app inbound | **app-sdl-prod-1 → Networking** | Public network access **Enabled** (employees use it from anywhere). If an old V1 private endpoint exists on this app, leave it; it does no harm |

### Step A5: Verify private DNS and SCM reachability from the admin PC (live)
```
nslookup app-sdl-internal-01.azurewebsites.net
nslookup app-sdl-internal-01.scm.azurewebsites.net
```
Both must return **10.10.1.5** (alias `…privatelink.azurewebsites.net`). Then in a browser on the same PC: `https://app-sdl-internal-01.azurewebsites.net/health/live`. Any answer (even an error page from the current content) proves the private path; from a phone on **mobile data** the same URL must show **403 Forbidden**.

If the `.scm` name doesn't resolve to 10.10.1.5, add the missing A record `app-sdl-internal-01.scm` → 10.10.1.5 in DC01's `privatelink.azurewebsites.net` zone (the only DNS change this guide may need).

### Step A6: Confirm PostgreSQL backups (live)
Portal → **psql-sdl-prod-019 → Settings → Backup and restore**: note the **retention period** (point-in-time restore window) and the **earliest restore point**. The upgrade is forward-only, so this is your rollback path (Part J).

---

## Part B: Preserve the V1 deployment

### Step B1: Keep the V1 package
Store `servicedesk-lite-deploy.zip` (V1) with the date in a safe folder. That exact file is what Part J redeploys.

### Step B2: Export the V1 app settings and general settings
On the admin PC:
```bash
az webapp config appsettings list -g sdl-rg-01 -n app-sdl-prod-1 -o json > v1-app-sdl-prod-1-settings.json
az webapp config show -g sdl-rg-01 -n app-sdl-prod-1 --query "{startup:appCommandLine, python:linuxFxVersion, alwaysOn:alwaysOn, http20:http20Enabled}" -o json > v1-app-sdl-prod-1-general.json
az webapp config appsettings list -g sdl-rg-01 -n app-sdl-internal-01 -o json > v1-app-sdl-internal-01-settings.json
```
The files contain **Key Vault references, not secret values**, but they also contain the Application Insights connection string: keep them in the same protected folder as the package, never in a repository.

---

## Part C: Configure and deploy the internal app (no user impact)

### Step C1: App settings of `app-sdl-internal-01`
Portal → **app-sdl-internal-01 → Settings → Environment variables → App settings → Advanced edit**. Keep any existing platform entries and make sure exactly these are present (values in Part D). **Apply → Confirm**.

Key points for this app:
- `APP_MODE=internal` and `SESSION_SECRET` → **`session-secret-internal`** (never the public app's secret).
- `DIRECTORY_SYNC_SCHEDULER=off` for now (Part K turns it on after the manual check in Part H).
- `DATABASE_URL` → the **existing** `database-url` secret (same `sdl_app` account as the public app).

### Step C2: General settings and startup command
**Configuration → General settings**: Python **3.12**, Startup Command exactly:
```
gunicorn -w 2 -k uvicorn.workers.UvicornWorker app.main:app --bind=0.0.0.0:8000 --timeout 120 --forwarded-allow-ips="*"
```
SCM/FTP basic auth **Off**, HTTPS Only **On**, Always on **On**. **Save**.

### Step C3: Deploy the package to the internal app (from the admin PC on the VPN)
`az webapp deploy` authenticates to the SCM endpoint with **Microsoft Entra ID**, so it works with SCM basic authentication disabled. The upload goes to the **private** SCM address (10.10.1.5); Azure management calls go to `management.azure.com` as usual. Cloud Shell **can't** reach a private SCM site; don't enable public access for it.
```bash
az webapp deploy --resource-group sdl-rg-01 --name app-sdl-internal-01 --src-path servicedesk-lite-v2-deploy.zip --type zip
```
Expect `"status": 4` / *Deployment has completed successfully* after 3–8 minutes (App Service installs `requirements.txt`; the app's outbound internet access to PyPI must work, as it did for V1).

The internal app now runs V2 code against the **0002** schema. That is expected and harmless: nobody uses the internal app yet, the scheduler is off, and `/health/ready` only checks the database connection. Don't sign in to it before Part E.

### Step C4: Health check (internal app)
**Monitoring → Health check → Enable**, path **`/health/ready`** → **Save**.

---

## Part D: App settings of both web apps (reference)

Names in **bold** differ between the two apps. Key Vault references use the existing secrets. `slotSetting` is `false` everywhere.

| Name | `app-sdl-prod-1` (public) | `app-sdl-internal-01` (internal) |
|---|---|---|
| **`APP_MODE`** | `employee` | `internal` |
| **`SESSION_SECRET`** | `@Microsoft.KeyVault(SecretUri=https://kv-sdl-prod-01.vault.azure.net/secrets/session-secret/)` | `@Microsoft.KeyVault(SecretUri=https://kv-sdl-prod-01.vault.azure.net/secrets/session-secret-internal/)` |
| **`DIRECTORY_SYNC_SCHEDULER`** | `off` (has no effect on the employee app) | `off` now; `on` in Part K |
| `ENVIRONMENT` | `production` | `production` |
| `AUTH_MODE` / `ALLOW_DEV_LOGIN` | `ldap` / `false` | `ldap` / `false` |
| `DATABASE_URL` | `@Microsoft.KeyVault(SecretUri=https://kv-sdl-prod-01.vault.azure.net/secrets/database-url/)` | same |
| `DB_SSLMODE` | `verify-full` | `verify-full` |
| `DB_POOL_SIZE` / `DB_MAX_OVERFLOW` | `2` / `1` | `2` / `1` |
| `LDAP_HOST` / `LDAP_PORT` / `LDAP_TLS_MODE` | `dc01.cryptiq.internal` / `636` / `ldaps` | same |
| `LDAP_DOMAIN` / `LDAP_BASE_DN` | `cryptiq.internal` / `DC=cryptiq,DC=internal` | same |
| `LDAP_CA_CERT` | `@Microsoft.KeyVault(SecretUri=https://kv-sdl-prod-01.vault.azure.net/secrets/ldap-ca-cert/)` | same |
| `LDAP_BIND_USER` | `svc-servicedesk@cryptiq.internal` | same |
| `LDAP_BIND_PASSWORD` | `@Microsoft.KeyVault(SecretUri=https://kv-sdl-prod-01.vault.azure.net/secrets/ldap-bind-password/)` | same |
| `STORAGE_ACCOUNT_URL` / `STORAGE_CONTAINER` | `https://stsdlprod01.blob.core.windows.net` / `attachments` | same |
| `APPLICATIONINSIGHTS_CONNECTION_STRING` | the existing resource's connection string | **the same** string (role names keep the apps apart) |
| `APPINSIGHTS_SAMPLING_RATIO` | `1.0` during acceptance, `0.5` afterwards | same |
| `MAX_UPLOAD_MB` | `5` | `5` |
| `SCM_DO_BUILD_DURING_DEPLOYMENT` | `true` | `true` |
| `WEBSITES_PORT` | `8000` | `8000` |

Optional (defaults are correct): `LDAP_PAGE_SIZE=500`, `DIRECTORY_SYNC_CHECK_SECONDS=60`, `DB_POOL_TIMEOUT=10`, `SESSION_MAX_HOURS=8`, `AUTHZ_REVALIDATE_MINUTES=15`, `DISPLAY_TZ=Asia/Karachi`, `DB_SSLROOTCERT` (default `certifi`; don't use `system`).

**Never set** on either app: `AUTH_MODE=dev`, `ALLOW_DEV_LOGIN=true`, `MIGRATION_DATABASE_URL`, storage keys / SAS / connection strings, `AZURE_CLIENT_ID`, `ApplicationInsightsAgent_EXTENSION_VERSION` (other than `disabled`), `SDL_SKIP_DOTENV`, `OTEL_SERVICE_NAME` (set automatically: `sdl-employee` / `sdl-internal`).

**Connection budget** (`sdl_app` has `CONNECTION LIMIT 15`): 2 apps × 2 workers × (pool 2 + overflow 1) = **12**; the readiness probe and the directory-sync thread borrow from the same pools (0 extra); one SSH diagnostic process = 1 → **13 ≤ 15**. Migrations use `sdl_migrator` and don't count. *Sandbox-verified: peak 12 under concurrent load on both apps plus a sync.*

---

## Part E: Write freeze and migration (maintenance window starts)

### Step E1: Announce and freeze writes on the public app
Employees (and, until now, IT staff) use V1 on `app-sdl-prod-1`. Tell IT staff and administrators that from now on they sign in at **`https://app-sdl-internal-01.azurewebsites.net`** (VPN / office network only). Block **all** users while keeping the app and its SCM site running:

Portal → **app-sdl-prod-1 → Settings → Networking → Inbound traffic configuration → Public network access → Enabled from select virtual networks and IP addresses** →
- **Main site:** *Unmatched rule action* **Deny**, and add one rule **Allow** with your admin PC's **public** IP (`whatismyip` from the admin PC), priority 100, name `upgrade-admin`.
- **Advanced tool site:** untick *Use main site rules*; *Unmatched rule action* **Allow** (Entra ID protects it; SCM basic auth stays off).
- **Save.**

Check from a phone on mobile data: `https://app-sdl-prod-1.azurewebsites.net/` → **403**. From the admin PC it still opens (V1). Nobody else can now create or change records.

### Step E2: Record the restore point and take an on-demand backup (live)
1. Note the exact time in UTC: on the admin PC run `powershell (Get-Date).ToUniversalTime().ToString('yyyy-MM-ddTHH:mm:ssZ')`. Write it down as **RESTORE POINT**.
2. Portal → **psql-sdl-prod-019 → Backup and restore → Backup now** (on-demand backup) with name `pre-v2-upgrade`, if the option is offered on your server; otherwise the automatic backups plus the restore point are sufficient.
3. Wait one minute so that any V1 request in flight has finished.

### Step E3: Run the migration once, from the internal app's SSH console
The internal app already runs the V2 package (Part C) and is reachable from the admin PC, so its SSH console works.

1. On the admin PC (VPN): Portal → **app-sdl-internal-01 → Development Tools → SSH → Go**.
2. Activate the app's environment:
   ```bash
   cd /home/site/wwwroot; [ -d antenv ] || cd "$(dirname "$(ls -d /tmp/*/antenv | head -1)")"; source antenv/bin/activate; python --version
   ```
3. Check the starting point: `python -m app.cli check database` → `revision 0002`.
4. Migrate (prompts for the `sdl_migrator` password; nothing is echoed or stored):
   ```bash
   python -m app.dbsetup migrate --host psql-sdl-prod-019.postgres.database.azure.com
   ```
   Expected:
   ```
   INFO  [alembic.runtime.migration] Running upgrade 0002 -> 0003, V2-2: per-type numbering, on-behalf creation, explicit priority, request types.
   INFO  [alembic.runtime.migration] Running upgrade 0003 -> 0004, V2-3: directory synchronisation run history and runtime settings.
   INFO  [alembic.runtime.migration] Running upgrade 0004 -> 0005, V2-4: change management and team approvals.
   0005 (head)
   ```
   *Sandbox-verified:* the same command from the same package upgraded a V1-populated 0002 database; all 14 V1 tables were identical row by row afterwards.
5. **Run it once.** The apps never migrate on start-up. Running it again is harmless (it prints `0005 (head)` and changes nothing), but there is no reason to.

**Fallback if the internal app's SSH console is not available:** run the same command from the admin PC with Python 3.12 in **Command Prompt**, inside the unpacked package (`py -3.12 -m venv v2env`, `v2env\Scripts\pip install -r requirements.txt`, `set DB_SSLMODE=verify-full`, then `v2env\Scripts\python -m app.dbsetup migrate --host psql-sdl-prod-019.postgres.database.azure.com`). This needs a network path from the PC to the PostgreSQL server; if the server is private-only, use the SSH route above. Never run it on both apps.

### Step E4: Verify the database from the internal app
Still in the SSH console:
```bash
python -m app.cli check
```
All lines **PASS**, including `database: schema migrations - revision 0005`, `ldap: LDAPS handshake … 'dc01.cryptiq.internal' verified`, `directory: service account bind`, `directory: mapped AD groups`, and `storage: Blob write/read/delete … ManagedIdentityCredential`. Then restart the internal app (**Overview → Restart**) so it starts cleanly on the new schema; `/health/ready` from the admin PC → `{"status":"ready"}`.

---

## Part F: Deploy V2 to the public app

### Step F1: Settings and startup command of `app-sdl-prod-1`
**Environment variables**: add `APP_MODE=employee`, `DB_POOL_SIZE=2`, `DB_MAX_OVERFLOW=1`, `DIRECTORY_SYNC_SCHEDULER=off`; check the rest against Part D (`SESSION_SECRET` stays **`session-secret`**). **Apply.** Startup command (General settings) is the same as Step C2.

### Step F2: Deploy
The public app's SCM site is public and uses Entra ID; run from the admin PC or Azure Cloud Shell:
```bash
az webapp deploy --resource-group sdl-rg-01 --name app-sdl-prod-1 --src-path servicedesk-lite-v2-deploy.zip --type zip
```
### Step F3: Check the start-up
**Monitoring → Log stream** of each app shows, per worker:
```
ServiceDesk Lite started (app_mode=employee, environment=production, auth_mode=ldap, db_sslmode=verify-full, ldap_tls=ldaps)
ServiceDesk Lite started (app_mode=internal, …)
```
`https://app-sdl-prod-1.azurewebsites.net/health/ready` (from the admin PC, which is allowed through the freeze) → `{"status":"ready"}`. If the log says `ServiceDesk Lite cannot start, configuration problems found:`, the next lines name each wrong setting.

---

## Part G: Verification with the freeze still on

### Step G1: Sign-in and site separation (live)
Use **separate private windows** per user on the admin PC.

| # | Where | User | Expected |
|---|---|---|---|
| 1 | `https://app-sdl-prod-1.azurewebsites.net` | `ali.khan` | Employee portal, two actions, three metrics |
| 2 | same | `bilal.it` (agent) | **Refused** (403, *This site is for employees…*), no session |
| 3 | same | `admin.it` | **Refused** (403), no session |
| 4 | `https://app-sdl-internal-01.azurewebsites.net` (VPN) | `bilal.it` | IT workspace, four KPI cards |
| 5 | same | `admin.it` | Administration dashboard, six KPI cards and service health |
| 6 | same | `ali.khan` | **Refused** (403, *This site is for IT staff and administrators…*), no session |
| 7 | public app: `/agent`, `/admin` | any | **404** (not mounted) |
| 8 | internal app from a phone on mobile data | — | **403 Forbidden** (private only) |

### Step G2: Diagnostics on the public app
SSH into **app-sdl-prod-1** (public SCM) → activate (Step E3.2 line) → `python -m app.cli check` → all **PASS**. Then:
```bash
python -m app.cli check-login ali.khan
```
`PASS AD sign-in over ldaps …` with role `employee`.

### Step G3: Blob Storage with both identities
1. As `ali.khan` on the public app: **Report an incident** with a small PNG attached → *Attached …*.
2. As `bilal.it` on the internal app (after Part H gives him a team): open it, download the PNG → identical file.
3. Portal → **stsdlprod01 → Containers → attachments → `tickets/INC…/<id>/`**: the blob exists; container access level **Private**.
4. Each app's SSH: `python -m app.cli attachments` → both lines **PASS** (V1 attachments are still listed and readable).

---

## Part H: Directory synchronization, teams and approvers (internal app)

### Step H1: Manual synchronization with the scheduler OFF, verified against DC01
1. As `admin.it` (internal app): **Users → Directory Synchronization**. *Next automatic run* shows nothing runs automatically while `DIRECTORY_SYNC_SCHEDULER=off`.
2. Click **Sync Now**. On the run page compare with **ADUC on DC01**:
   - **Groups read** shows SDL-Employees, SDL-Agents and SDL-Admins with the member counts you expect (nested groups included).
   - **Newly discovered users**: SDL group members who never signed in, with the right role and department.
   - **Conflicts**: empty (Step A3). Anyone listed is refused at sign-in until fixed in AD; fix it and **Sync Now** again.
   - **Disabled users** / **Group membership removed**: only accounts that really are disabled or out of the SDL groups. Reassign any *Open work* listed.
3. A **failed** run changed nothing: read the error (`unreachable`, `tls_error`, `group_not_found`, …), fix, repeat. A **blocked** run means many active users would lose access: check **AD Role Mappings** and `LDAP_BASE_DN` before ticking *Confirm a large removal*.
4. Spot-check two users under **Users** and their **Account History** (source `ad_sync`).

### Step H2: Assignment team membership
**Teams & Members → each team → Add IT staff…**. Only users whose single role is IT agent can be added. Every agent who works tickets must be an active member of the teams whose tickets they handle (team-scoped queues).

### Step H3: Two approvers per team (change management)
For every team that implements changes: **Teams & Members → team → Approval configuration** → *Primary approver* and *Secondary approver* (two different eligible active members) → **Save configuration**. Then **Change Approval Owners** must show **Ready** for each team. A team without a configuration can still have drafts, but submission is refused.

---

## Part I: Cut-over

### Step I1: Lift the write freeze
**app-sdl-prod-1 → Networking → Public network access → Enabled from all networks** (or restore exactly the V1 setting you noted), remove the `upgrade-admin` rule, **Save**. From a phone on mobile data the employee portal opens.

### Step I2: Health checks
Both apps: **Monitoring → Health check** enabled on `/health/ready` and healthy.

---

## Part J: Recovery procedures

| Situation | What to do |
|---|---|
| `az webapp deploy` fails on the internal app | You're off the VPN, or `app-sdl-internal-01.scm…` doesn't resolve to 10.10.1.5 (Step A5), or your account lacks rights. **Never** enable public access to fix it. Nothing has changed for users yet |
| Build fails (`pip install` errors) | The app's outbound internet (PyPI) is blocked; fix routing/NSG, redeploy. Users unaffected |
| A migration fails part-way | Each migration is its own transaction: the database stays at the last completed revision (e.g. 0003). Keep the freeze, read the error, fix the cause, run `migrate` again (it continues from there). V1 data is untouched by a failed step |
| Migration can't be completed, or V2 must be abandoned **before** lifting the freeze | 1. **psql-sdl-prod-019 → Overview → Restore** → *point in time* = your **RESTORE POINT** (Step E2) → new server `psql-sdl-prod-019-r` (same region, same network settings). 2. Key Vault `database-url` → **+ New Version** with the new host name. 3. `app-sdl-prod-1`: restore the V1 settings from `v1-app-sdl-prod-1-settings.json` (remove `APP_MODE`), startup command unchanged, `az webapp deploy … --src-path servicedesk-lite-deploy.zip` (V1). 4. Restart, verify V1, lift the freeze. The internal app can stay on V2 unused, or be stopped |
| Problems found **after** the freeze is lifted | Prefer fixing forward (V2 package, same steps). Going back to V1 means a point-in-time restore and **losing everything entered since the restore point**: V1 code can't run on the 0005 schema |
| A Key Vault reference shows a red cross | **Environment variables** → the setting → reason (`AccessToKeyVaultDenied` = identity lacks *Key Vault Secrets User*; `SecretNotFound` = name). Fix, **Restart** |
| `/health/ready` 503 on one app | That app's SSH → `python -m app.cli check database` |
| Directory sync failed | Nothing was changed (by design). `python -m app.cli check ldap` / `check directory` on the internal app; fix; **Sync Now** |

---

## Part K: Enable automatic directory synchronization

Only after Step H1 succeeded against DC01:
1. **app-sdl-internal-01 → Environment variables** → `DIRECTORY_SYNC_SCHEDULER` = **`on`** → **Apply** (restart).
2. **Users → Directory Synchronization**: *Run automatically* ticked, interval **15** minutes (5–1440).
3. After one interval the run history shows an **Automatic** run, status *success*. With two workers there is exactly one run per interval (PostgreSQL lock). *Sandbox-verified with 2 Gunicorn workers.*
4. To pause later: untick *Run automatically* (no restart) or set the setting to `off`.

---

## Part L: Concurrent sessions (live)

| # | Do | Expected |
|---|---|---|
| 1 | Sign in as `ali.khan` on the public app in two browsers (or PC + phone) | Both work independently |
| 2 | In the same browser profile also sign in as `bilal.it` on the internal app (VPN) | Both sites stay signed in (separate host-only cookies `sdl_session` / `sdl_internal`) |
| 3 | Sign out of the public app in one browser | That browser is signed out; Ali's other browser and Bilal's internal session continue |
| 4 | Sign in as `sara.ahmed`, `usman.it`/`bilal.it` and `admin.it` at the same time | Each sees only their own portal / workspace |
| 5 | Disable a test user in ADUC, then **Sync Now** (or wait ≤ 15 min) | That user's sessions end on their next request; others are unaffected |
| 6 | Two agents open the same ticket and press **Update** at the same time | One succeeds; the other gets "changed by someone else" and reloads; nothing lost |

---

## Part M: Application Insights (live)

Both apps send to the **same** resource with different role names. Portal → Application Insights → **Logs**:

```kusto
// Requests per app (last hour)
requests
| where timestamp > ago(1h)
| summarize requests = count(), failed = countif(success == false), p95_ms = percentile(duration, 95) by cloud_RoleName
```
```kusto
// Sign-ins and refusals per app
requests
| where timestamp > ago(1d) and name has "POST /login"
| summarize count() by cloud_RoleName, resultCode
```
```kusto
// Dependencies (PostgreSQL, Blob, Entra/MSI) per app
dependencies
| where timestamp > ago(1h)
| summarize calls = count(), failed = countif(success == false) by cloud_RoleName, type, target
| order by calls desc
```
```kusto
// The employee app never serves IT/admin pages (expect only 404s)
requests
| where cloud_RoleName == "sdl-employee" and (url has "/agent" or url has "/admin")
| summarize count() by resultCode
```
```kusto
// Directory synchronization activity (internal app only)
traces
| where cloud_RoleName == "sdl-internal" and message has "Directory sync"
| project timestamp, message
| order by timestamp desc
```
```kusto
// Exceptions per app
exceptions
| where timestamp > ago(1d)
| summarize count() by cloud_RoleName, type, outerMessage
```
Workspace-based resources also expose `AppRequests`, `AppDependencies`, `AppTraces`, `AppExceptions` with the column **`AppRoleName`**. Expected role names: **`sdl-employee`** and **`sdl-internal`** only. Make sure the platform's code-less Python agent is **off** on both apps (**Settings → Application Insights**), otherwise requests are counted twice.

---

## Part N: End-to-end acceptance checklist (live)

| # | Role / app | Do | Expected |
|---|---|---|---|
| 1 | Employee / public | **Report an incident** (no priority chosen → **Submit**) | "Choose a priority…" — nothing saved |
| 2 | Employee / public | Report it with **P2 High**, category *Hardware*, PNG attached | `INC…` created; SLA: respond 30 min, resolve 8 h |
| 3 | Employee / public | **Raise a service request** (*Software license*, required-by date) | `REQ…` number |
| 4 | Agent / internal | **Unassigned Tickets** → the incident (only your teams' tickets and unrouted ones are listed) | Listed; another team's tickets are not |
| 5 | Agent / internal | **Assign to me**, post an **Internal work note**, then a **Public comment** | First response recorded only at the public comment; the employee sees the comment, never the note |
| 6 | Agent / internal | **Create → New Incident** on behalf of an employee via *Telephone* | Requester = employee, Created by = you, channel shown |
| 7 | Agent / internal | Resolve with code and notes; employee **Confirm fixed & close** | Closed; resolution SLA met/breached shown in reports |
| 8 | Agent / internal | **Create → New Change Request** (team with approvers, plans, start < end) → **Submit** | `CHG…`, Awaiting Approval, both approvers notified |
| 9 | Approver 1 | **My Pending Approvals** → **Approve** | 1 of 2; Schedule still disabled |
| 10 | Approver 2 | **Reject** (reason required) | Rejected; requester notified with the reason |
| 11 | Requester | **Edit** (e.g. backout plan) → **Resubmit** | Round 2 with a fresh approver snapshot; round 1 kept |
| 12 | Both approvers | **Approve** | Approved |
| 13 | Requester | Edit the planned start | Round 2 **invalidated**, back to Draft; resubmit; both approve |
| 14 | Team member | **Schedule → Start implementation → Implementation complete → Close** (outcome + notes) | Closed; full history and audit |
| 15 | Admin / internal | **Change Approval Owners**; reassign a pending approver on a submitted change (reason) | Reassigned; still two approvals needed; admin can't approve |
| 16 | Admin / internal | **Dashboard**: six KPIs, open/resolved/closed table, PostgreSQL/AD/Blob **green**, last sync | Real numbers; links open filtered lists |
| 17 | Admin / internal | **Audit Log** (`login.*`, `change.*`, `approval.*`, `directory.sync`, `admin.*`), **Reports** (+ CSV) | Complete trail; changes not in SLA reports |
| 18 | Any | Phone (mobile data): public portal works; internal URL → 403 | Separation confirmed |
| 19 | Admin / internal | Part M queries | Two role names; no unexpected exceptions |
| 20 | Admin / internal | **Directory Synchronization** after Part K | Automatic runs succeed every interval |

---

## Part O: Maintenance

| Task | How |
|---|---|
| Deploy a new version | Build `servicedesk-lite-v2-deploy.zip` (`python scripts/make_deploy_zip.py`); `az webapp deploy` to **app-sdl-internal-01** (admin PC on VPN) and **app-sdl-prod-1**; if a release adds migrations, run `python -m app.dbsetup migrate` **once** from the internal app's SSH |
| Diagnostics | SSH (either app) → `python -m app.cli check`; **Admin → System Health** |
| Rotate `ldap-bind-password` / `session-secret*` / `database-url` | New Key Vault secret version → **Restart** the affected app(s). Rotating a session secret signs everyone out of that app only |
| Revoke a user immediately | Disable in AD → **Sync Now** (or *Revoke sessions* on the user page) |
| Attachment consistency | SSH → `python -m app.cli attachments` |
| Pause automatic sync | Untick *Run automatically* |
