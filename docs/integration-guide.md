# Technical integration guide

## Connection details

Use the fresh lab after following the [quick start](../README.md). These addresses are local to the machine running Docker.

| Parameter | Value |
| --- | --- |
| API base URL | `http://127.0.0.1:8001` |
| Issuer | `http://localhost:8081/realms/fintech-lab` |
| Token URL | `http://localhost:8081/realms/fintech-lab/protocol/openid-connect/token` |
| Grant | `client_credentials` |
| Client authentication | HTTP Basic (client ID and secret) |
| Audience | `fintech-api` |
| Reader | `fintech-api-client` / `invoice:read` |
| Writer | `fintech-api-writer` / `invoice:read`, `invoice:write` |

Secrets are generated locally in `.env.fresh`; never send them by email or attach them to a ticket. The realm template configures a 300-second access token lifetime. Use the actual `expires_in` returned by the token endpoint, not a hardcoded expiry. Refresh by requesting another client-credentials token, not by assuming a refresh token is issued.

## First authenticated request (PowerShell)

From the repository root, load the local generated values without displaying them:

```powershell
$cfg = Get-Content .env.fresh -Raw | ConvertFrom-StringData
$basic = [Convert]::ToBase64String([Text.Encoding]::UTF8.GetBytes("fintech-api-client:$($cfg.FRESH_READER_SECRET)"))
$auth = Invoke-RestMethod -Method Post -Uri "http://localhost:8081/realms/fintech-lab/protocol/openid-connect/token" -Headers @{Authorization="Basic $basic"} -ContentType "application/x-www-form-urlencoded" -Body @{grant_type="client_credentials"}
Invoke-RestMethod -Uri "http://127.0.0.1:8001/invoices" -Headers @{Authorization="Bearer $($auth.access_token)"}
Remove-Variable cfg,basic,auth
```

The response contains synthetic invoice records with `id`, `customer`, `amount`, `currency` and `status`. GET is read-only. Do not print or log the `$auth` object.

## Create an invoice

Request `POST /invoices` with a Writer token and `Content-Type: application/json`:

```json
{"customer":"Demo Customer","amount":10.25,"currency":"EUR"}
```

Expected status: 201; the response includes the assigned ID and `pending` status. Customer is 1–255 characters, amount is positive with up to 12 digits and 2 decimal places, currency is three uppercase letters. The API does not enforce a complete ISO currency catalogue. A Reader token returns 403. Do not retry POST automatically after an ambiguous timeout; inspect the result first to avoid duplicate writes. Idempotency keys are not implemented.

## Python and Postman

The repository's `FinTechClient` SDK was validated against the original lab (8000/8080). It supports client credentials, token caching with an expiry safety margin, invoice retrieval and invoice creation. For the fresh environment, set its `base_url` and `token_url` instance attributes to the fresh endpoints before calling its methods. The following read-only example uses the generated local secret; run with the project Python dependencies installed:

```python
from pathlib import Path
from fintech_sdk import FinTechClient

values = dict(line.split('=', 1) for line in Path('.env.fresh').read_text().splitlines()
              if line and not line.startswith('#'))
client = FinTechClient('fintech-api-client', values['FRESH_READER_SECRET'])
client.base_url = 'http://127.0.0.1:8001'
client.token_url = 'http://localhost:8081/realms/fintech-lab/protocol/openid-connect/token'
print(client.get_invoices())
```

For Postman use OAuth 2.0 / Client Credentials, the token URL above, and Basic authorization for client authentication. Use only a local secret variable or vault entry; never export a populated environment, token or secret. Request a token and apply it as Bearer authorization to the invoice endpoint. Repeat with the Writer only when a write is required. Do not send real tokens to public echo services.

## Troubleshooting matrix

| Status / symptom | Diagnostic approach |
| --- | --- |
| Token endpoint 401 | Verify client ID, corresponding secret, enabled service account, correct realm and endpoint. |
| API 401 | Check Bearer format, expiry, issuer, audience and signature; obtain a fresh token. |
| API 403 | Check `realm_access.roles` and client scope mapping; use the intended least-privilege client. |
| API 422 | Inspect the validation error and correct the request body; do not retry unchanged. |
| API 503 | Inspect `/ready`, dependency logs, and JWKS availability. A cached signing key can allow some requests during an outage. |
| Connection refused | Check local ports, Docker status and application startup logs. |

Record the timestamp (UTC), method, path, status, sanitized response and `X-Request-ID` for support. Never include a Bearer token, Basic header, secret, database password or real financial information. See [incident reports](incident-reports.md).
