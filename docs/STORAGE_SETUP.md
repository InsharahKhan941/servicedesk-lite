# Blob Storage for attachments

> **Deploying?** Follow [AZURE_DEPLOYMENT.md](AZURE_DEPLOYMENT.md), the single sequential guide. This page is background and reference detail.

Target: storage account **`stsdlprod01`**, private container **`attachments`**, reached by **`app-sdl-prod-1`**'s system-assigned managed identity, which has **Storage Blob Data Contributor** on the container.

- No storage keys, connection strings or SAS tokens are used anywhere in the app.
- The container stays private. Every download is streamed through the app after a permission check.
- None of the steps below change Azure resources unless a step explicitly says so. They're checks.

## 1. How it works

| | |
|---|---|
| **Files** | Stored in Blob Storage at `tickets/<ticket number>/<attachment id>/<safe file name>`, for example `tickets/INC000012/3f2c…/vpn-error.png` |
| **Metadata** | Stored in PostgreSQL (`sdl.ticket_attachments`): original name, size, type, SHA-256, uploader, time, blob path |
| **Identity** | Production: `ManagedIdentityCredential` (the App Service system-assigned identity). Local: `DefaultAzureCredential` (your `az login`). |
| **Limits** | `MAX_UPLOAD_MB` per file (default 5), up to 5 files per upload. Allowed types: PNG, JPG, GIF, PDF, TXT, LOG, CSV, DOCX, XLSX. The content must match the type, so an `.exe` renamed to `.png` is refused. |
| **Who** | **Employees:** their own tickets. **Agents and admins:** any ticket. Nobody can add files to a **Closed** ticket, but existing files stay downloadable. Other people's files return 404. |

**Upload order (no broken records):**
1. The file is validated.
2. The blob is uploaded. If storage fails here, **nothing** is written to the database.
3. The metadata row, the history entry and the notification are committed together. If that commit fails, the blob is deleted again.

`python -m app.cli attachments` finds the rare leftover blob, which happens only if both the commit and the clean-up fail.

## 2. App Service environment variables

Portal → `app-sdl-prod-1` → **Settings → Environment variables → App settings**:

| Name | Value | Notes |
|---|---|---|
| `STORAGE_ACCOUNT_URL` | `https://stsdlprod01.blob.core.windows.net` | Required. Must start with `https://`, with no container name and no SAS. |
| `STORAGE_CONTAINER` | `attachments` | Required |
| `MAX_UPLOAD_MB` | `5` | Optional (default 5) |

Don't add `AZURE_STORAGE_CONNECTION_STRING`, an account key, a SAS token or `AZURE_CLIENT_ID`. A system-assigned identity needs none of them.

## 3. Read-only checks in the Azure Portal (before first use)

1. **Identity is on.** `app-sdl-prod-1` → **Settings → Identity → System assigned**: Status **On**. Note the *Object (principal) ID*.
2. **Role assignment.**
   - Go to `stsdlprod01` → **Data storage → Containers → attachments → Access Control (IAM) → Role assignments**.
   - **Storage Blob Data Contributor** must be listed for `app-sdl-prod-1` (type *App Service*, scope *This resource*, the container).
   - A new assignment can take up to about 10 minutes to apply.
3. **Container is private.** In *Containers*, `attachments` shows **Anonymous access level: Private**.
4. **Network.**
   - Go to `stsdlprod01` → **Security + networking → Networking**.
   - If public network access is *Enabled from all networks*, nothing else is needed. Authentication still requires the identity.
   - If it's *Enabled from selected virtual networks and IP addresses*, the App Service's VNet-integration subnet must be in the list. Otherwise uploads fail with `AuthorizationFailure`.
   - Changing this setting is your decision; the app works with either.
5. **Optional hardening (your decision; it changes the account):**
   - *Settings → Configuration*: **Allow Blob anonymous access = Disabled**.
   - **Allow storage account key access = Disabled**. The app never uses keys, so it keeps working.

## 4. Verify after deployment (App Service SSH console)

```bash
python -m app.cli check storage
```

Expected:
```
PASS  storage: Blob write/read/delete  - container 'attachments' with ManagedIdentityCredential
PASS  storage: Container is private  - anonymous access refused (HTTP 409)
```
(The HTTP code can differ; any refusal is a pass.)

- The first check uploads, reads back and deletes a tiny probe blob under `_diagnostics/`, using the managed identity. This is exactly what the app needs.
- The second check tries an anonymous listing, which must be refused. Azure typically answers 409 when anonymous access is disabled on the account, and 404 when only the container is private.

```bash
python -m app.cli attachments
```
This compares the rows with the blobs. Expect `PASS` for both lines. To remove orphaned blobs older than one hour, add `--delete-orphans`. It never touches files that have a row.

## 5. Browser test against your real storage account

1. As **ali.khan**: report an incident and attach a screenshot. You should see *Attached …*, then the file in the Attachments panel with its size, uploader and time.
2. In the Portal: `stsdlprod01` → Containers → `attachments` → `tickets/INC…/…/` should contain the blob.
3. As **bilal.it**: open the ticket, download the screenshot (it should be identical), then upload a PDF.
4. As **ali.khan**: the PDF is listed. Download it.
5. As **sara.ahmed**: paste the download link (`/attachments/<id>`) that Ali used. You should get **404 Not found**. As admin, *Admin → Audit log* shows `permission.denied` for target type `attachment`.
6. Open `https://stsdlprod01.blob.core.windows.net/attachments/<blob path>` directly in a browser. You must get an error, never the file.

## 6. Troubleshooting

| `check storage` says | Meaning | Fix |
|---|---|---|
| `AuthorizationPermissionMismatch` (403) | The identity has no data role on the container, or the assignment hasn't applied yet | Check § 3.2, and wait 10 minutes after assigning |
| `AuthorizationFailure` (403) | The storage firewall blocked the request | § 3.4 |
| `CredentialUnavailableError` / `ManagedIdentityCredential` | The system-assigned identity is off | § 3.1 |
| `ContainerNotFound` | The name in `STORAGE_CONTAINER` is wrong | Use `attachments` |
| `ServiceRequestError` / timeout | DNS or network | Check `STORAGE_ACCOUNT_URL` and the network rules |

Users never see these details. If an upload fails they're told that file storage isn't responding, that nothing was saved, and to try again. The ticket itself keeps working. The technical cause is in the App Service log and Application Insights (`sdl.storage` / `sdl.attachments` loggers, and Blob calls as dependencies).

## 7. Local development

- Locally the app uses `DefaultAzureCredential`, which signs in with `az login`. To use the real container from your PC, your own account needs Storage Blob Data Contributor on it. That's a role assignment, so it's your decision.
- Without that role, everything except attachments works, and uploads show the friendly storage message.
- The automated tests never touch Azure: they use an in-memory store and the Azurite emulator (TESTING.md § 5).
