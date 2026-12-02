# Monitoring with Application Insights

> **Deploying?** Follow [AZURE_DEPLOYMENT.md](AZURE_DEPLOYMENT.md), the single sequential guide. This page is background and reference detail.

ServiceDesk Lite sends telemetry to your **existing** Application Insights resource through Azure Monitor OpenTelemetry. Nothing new is created. Telemetry is optional: without it, or if it fails, the app runs normally.

## What is collected

| Application Insights view | What you'll see |
|---|---|
| **Performance / Transaction search → Requests** | Every page and form, named by route (`GET /agent/tickets/{number}`, `POST /portal/new` …), with status code and response time |
| **Dependencies** | PostgreSQL calls (`SELECT`/`INSERT`/`UPDATE` on `psql-sdl-prod-019…:5432 | servicedesk`), plus Blob Storage calls (`PUT`/`GET …/attachments/tickets/…` and `ContainerClient.upload_blob` / `BlobClient.download_blob`; verified against the fake ingestion endpoint in Phase 4) |
| **Failures → Exceptions** | Unhandled errors and database outages, by exception type |
| **Logs → traces** | Application log lines from the `sdl.*` loggers: sign-ins, audit summaries, readiness failures, directory sync |

Health probes (`/health`, `/health/live`, `/health/ready`) and static files are excluded. The same secret-redaction filter used for the console log is applied before log lines are sent.

This was checked against a local capture of the ingestion endpoint: requests, PostgreSQL dependencies, exceptions and logs all arrived.

## Settings

| App setting | Value |
|---|---|
| `APPLICATIONINSIGHTS_CONNECTION_STRING` | Your resource's connection string (Application Insights → Overview → *Connection string*). App Service adds it automatically if you link the resource under **Settings → Application Insights**. |
| `APPINSIGHTS_SAMPLING_RATIO` | Optional. Default `0.5` keeps half of the request traces, which controls cost. Use `1.0` during the demonstration so every request appears. |

## Turn off the portal's code-less agent

The app instruments itself. If the App Service **Application Insights** blade also has the code-less Python agent enabled, every request is recorded twice:
- In the portal, go to Web app → **Settings → Application Insights**. If *Instrument your application* shows the Python agent **On**, switch it **Off**, keep the resource linked, and **Apply**.
- If the app setting `ApplicationInsightsAgent_EXTENSION_VERSION` exists, set it to `disabled`.

## Demo queries (Application Insights → Logs)

```kusto
requests | where timestamp > ago(1h) | summarize count(), avg(duration) by name | order by count_ desc
dependencies | where timestamp > ago(1h) and type == "postgresql" | summarize count(), avg(duration) by name
exceptions | where timestamp > ago(1d) | summarize count() by type
traces | where message startswith "audit login" | project timestamp, message | order by timestamp desc
```

## Attachments (Phase 4)

- Logs: `sdl.attachments` writes `Attachment stored: ticket=… attachment=… size=…` and `Attachment downloaded: …`; `sdl.storage` writes upload/download failures with the Azure error code only (never tokens or file contents).
- Useful query (Logs):
  ```kusto
  dependencies | where target has "blob.core.windows.net" | summarize count(), failed=countif(success == false) by name, resultCode
  ```
- Blob paths contain the ticket number and an ASCII version of the file name; no token or SAS ever appears in a URL.
