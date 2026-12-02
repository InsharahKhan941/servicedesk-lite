# Database setup and migrations

> **Deploying?** Follow [AZURE_DEPLOYMENT.md](AZURE_DEPLOYMENT.md), the single sequential guide. This page is background and reference detail.

Target: Azure Database for PostgreSQL Flexible Server **18** (`psql-sdl-prod-019`), database `servicedesk`.
The same steps work locally with PostgreSQL 16, 17 or 18.

## Accounts

| Account | Used by | Can do |
|---|---|---|
| `sqladmin` (server admin) | **You**, once, to create the two roles below | Everything. **Never** used by the app. |
| `sdl_migrator` | You, when running migrations | Owns the `sdl` schema: creates and changes tables |
| `sdl_app` | The web app (`DATABASE_URL`) | Read/write normal tables. Only **insert and read** `ticket_history`, `account_history`, `audit_logs`. No deletes (except team and role memberships), no schema changes. At most 15 connections. |

The history and audit tables also have triggers that reject UPDATE, DELETE and TRUNCATE for every account, including the owner.

**Connection budget.** Two Gunicorn workers × (3 pooled + 2 overflow) = at most **10** app connections. The role limit is 15, which leaves room for the SSH console and migrations on the 1 GiB server.

**TLS.** All setup commands connect with `sslmode=verify-full`, checking the chain and the server name against the `certifi` CA bundle. That bundle includes Azure PostgreSQL's roots: DigiCert Global Root G2 and Microsoft RSA Root CA 2017.

> **Why not `sslrootcert=system`?** The PostgreSQL driver (psycopg-binary) bundles its own OpenSSL. Its default certificate directory points to a path on the machine where the driver was built, so `system` only works if `SSL_CERT_FILE`/`SSL_CERT_DIR` is set. This was tested: `system` failed while an explicit CA file passed. The app therefore defaults to `DB_SSLROOTCERT=certifi`, and refuses `system` when those variables are missing.

---

## A. Azure: first deployment (bootstrap)

**The chicken-and-egg problem.** The app needs `DATABASE_URL` to start. But the real value uses the `sdl_app` password, and you only create that password in step A5, from the App Service SSH console. The SSH console only works while the app is running.

**The answer.** The app never connects to the database while starting up. So for the first deployment, `DATABASE_URL` is a **placeholder** with a dummy password:
- The app starts and the SSH console works.
- `/health/live` returns 200, and `/health/ready` returns 503 until step A8.
- Sign-in pages show "Service temporarily unavailable" until then.

The bootstrap was tested with the exact startup command: the app started in production mode with a placeholder URL, and the setup commands worked.

| Step | What | Where |
|---|---|---|
| A1 | Start the PostgreSQL server | Portal |
| A2 | Set a **placeholder** `DATABASE_URL` and the other app settings | Portal → `app-sdl-prod-1` → Settings → Environment variables |
| A3 | Deploy the code (Phase 6) and open SSH | Portal → Development Tools → SSH |
| A4 | Check that the `servicedesk` database exists and is owned by `sqladmin` | Automatic in A5 (you can also check it by hand) |
| A5 | Create the roles `sdl_migrator` and `sdl_app` | SSH |
| A6 | Run the migrations | SSH |
| A7 | Store the real `database-url` in Key Vault | Portal (password typed in the browser only) |
| A8 | Point `DATABASE_URL` at Key Vault, restart, verify | Portal + SSH |

**A1. Start the server.** Portal → `psql-sdl-prod-019` → **Start**, and wait for *Available*.

**A2. Placeholder setting.** In the web app, add `DATABASE_URL` with this exact value. It isn't a secret; the password part is literally the word `placeholder`:

```
postgresql+psycopg://sdl_app:placeholder@psql-sdl-prod-019.postgres.database.azure.com:5432/servicedesk
```

Also set `ENVIRONMENT=production`, `DB_SSLMODE=verify-full`, the LDAP settings, `SESSION_SECRET` (Key Vault reference) and the storage settings. Phase 6 gives the full list.

**A3. Open SSH.** Portal → `app-sdl-prod-1` → **Development Tools → SSH → Go**, then:

```bash
cd /home/site/wwwroot
source antenv/bin/activate 2>/dev/null || true
python --version          # 3.12.x
```

If there's no `antenv`, `ls /tmp/*/antenv` shows where App Service unpacked the build; `cd` into that folder instead.

**A4. Database ownership.** `create-roles` checks this automatically. It stops **without changing anything** if the database is missing or not owned by the admin user, and it never changes ownership. To check by hand, from any PostgreSQL client signed in as `sqladmin`:

```sql
SELECT datname, pg_get_userbyid(datdba) AS owner FROM pg_database WHERE datname = 'servicedesk';
```

The owner must be `sqladmin`. If it's something else (for example `azure_pg_admin`), stop and tell me. Don't change the owner yourself.

**A5. Create the roles.** You're prompted, at hidden prompts, for the `sqladmin` password and then a new password for each role.

```bash
python -m app.dbsetup create-roles --host psql-sdl-prod-019.postgres.database.azure.com
```

> **Tip:** for `sdl_app` choose **24+ letters and digits only**, for example from a password manager with symbols switched off. Then the connection string needs no URL encoding in step A7.

Expected output:
```
  Database 'servicedesk' exists and is owned by sqladmin.
  Password set for sdl_migrator.
  Password set for sdl_app.
Roles ready: sdl_migrator (migrations), sdl_app (web app).
```

**A6. Run the migrations** as `sdl_migrator` (password prompt):

```bash
python -m app.dbsetup migrate --host psql-sdl-prod-019.postgres.database.azure.com
```

It should end with `0002 (head)`. Phase 5 added **0002** (team memberships are retired instead of deleted, so closed tickets keep their engineer). It's additive: three columns with safe defaults, and existing members stay active.

**A7. Store the connection string, without exposing the password.** First check the `sdl_app` password:

```bash
python -m app.dbsetup database-url --host psql-sdl-prod-019.postgres.database.azure.com
```

It tests the password over verify-full TLS, then prints the value to store with `<password>` in place of the password. It **never prints the password**. If the password contains characters that must be URL-encoded, it lists only those characters and their codes (for example `@ → %40`).

Then, in the **Azure Portal** (not the terminal):
1. `kv-sdl-prod-01` → **Objects → Secrets → + Generate/Import**.
2. Name `database-url`. In *Secret value*, paste the printed line and replace `<password>` with the real `sdl_app` password, encoded if the tool said so.
3. **Create**.

The password only exists in your password manager, the browser field and Key Vault. It isn't in shell history, terminal output, app settings, logs or GitHub.

**A8. Switch to the Key Vault reference and verify.**
1. Web app → Environment variables → change `DATABASE_URL` to:
   ```
   @Microsoft.KeyVault(SecretUri=https://kv-sdl-prod-01.vault.azure.net/secrets/database-url/)
   ```
2. **Apply**. The Source column should show a green Key Vault tick.
3. The app restarts. Then, in a new SSH session, run:
   ```bash
   python -m app.cli check database
   ```

   You should see `PostgreSQL 18.x`, `user sdl_app`, TLS 1.3, `chain and hostname verified (verify-full)`, `revision 0002`, and all permission checks passing.
4. `https://<your app hostname>/health/ready` now returns `{"status": "ready"}`. Use the hostname from the web app's **Overview** page.

**Health check path.** If you enable App Service **Health check** (`/health/ready`), do it **after** A8. During the bootstrap, readiness correctly reports 503. Readiness uses one probe at a time with a 3-second timeout, and caches the result for 5 seconds, so it can't pile up connections during an outage.

**TLS is enforced for the tools too.** `dbsetup` and Alembic always use `sslmode=verify-full` by default. With `ENVIRONMENT=production` they **refuse** any other mode, even if `DB_SSLMODE` is set to something else.

## B. Later migrations (every release that changes the schema)

1. Start the server if it's stopped.
2. Deploy the new code.
3. In the SSH console:
   ```bash
   python -m app.dbsetup migrate --host psql-sdl-prod-019.postgres.database.azure.com
   ```

Migrations are **forward-only**:
- Downgrades are refused in production, and the baseline can't be downgraded at all.
- Changes are additive: new tables, or new columns that are nullable or have defaults.
- Data is never reset.
- Two people running `migrate` at once is safe, because a database lock serialises them.

## C. Local PostgreSQL (development and tests)

1. Install PostgreSQL 18 for Windows from postgresql.org (EDB installer) and remember the `postgres` password. Then create the database: in pgAdmin, *Databases → Create → `servicedesk`*, or with
   ```
   createdb -U postgres servicedesk
   ```
2. In `.env` set `DB_SSLMODE=disable`. The local server has no TLS; this is allowed only when `ENVIRONMENT=local`.
3. From the project folder:
   ```powershell
   .venv\Scripts\python -m app.dbsetup create-roles --host localhost --admin-user postgres
   .venv\Scripts\python -m app.dbsetup migrate --host localhost
   ```
4. Set `DATABASE_URL=postgresql+psycopg://sdl_app:<password>@localhost:5432/servicedesk` in `.env`. Run `.venv\Scripts\python -m app.dbsetup database-url --host localhost` to check the password and see which characters, if any, need URL encoding.
5. Check:
   ```powershell
   .venv\Scripts\python -m app.cli check database
   ```

## D. psql alternative

If you prefer psql, `deploy/db_roles.sql` contains the same role statements with `\password` prompts:

```
psql "host=<server> dbname=servicedesk user=sqladmin sslmode=verify-full sslrootcert=<ca-file>" -f deploy/db_roles.sql
```

Then run the migrations with `python -m app.dbsetup migrate`.
