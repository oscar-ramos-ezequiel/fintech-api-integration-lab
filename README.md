# FinTech API Integration & Technical Support Lab

A hands-on, local FinTech integration lab demonstrating secure machine-to-machine API access, technical customer onboarding, incident diagnosis and automated container delivery. All invoice records and customer names are synthetic. This is an independent portfolio project, not a production financial service.

[![CI/CD](https://github.com/oscar-ramos-ezequiel/fintech-api-integration-lab/actions/workflows/ci.yml/badge.svg)](https://github.com/oscar-ramos-ezequiel/fintech-api-integration-lab/actions/workflows/ci.yml)

## Project at a glance

| Capability | Implementation |
| --- | --- |
| API | Python 3.12, FastAPI, OpenAPI, Pydantic |
| Identity | Keycloak, OAuth 2.0 Client Credentials, RS256 JWT, JWKS |
| Authorization | Realm roles, issuer and audience validation, Reader/Writer separation |
| Data | PostgreSQL 17, SQLAlchemy, persistent Docker volumes |
| Integration | Python SDK, token caching, Postman/manual API testing |
| Operations | JSON logs, request IDs, liveness/readiness, incident reports |
| Delivery | GitHub Actions, automated tests, Docker builds, GHCR commit-SHA tags |

## Architecture

```mermaid
flowchart LR
    C[Client / SDK / Postman]
    subgraph Local[Local Docker Compose - fintech-fresh]
        K[Keycloak 8081]
        A[FastAPI 8001]
        P[(PostgreSQL)]
        KV[(Identity volume)]
        PV[(Database volume)]
        A -->|Internal JWKS| K
        A -->|SQLAlchemy| P
        K --- KV
        P --- PV
    end
    C -->|Client credentials| K
    C -->|Bearer JWT| A
    G[GitHub Actions] -->|Test and build| R[GHCR]
    R -->|Pinned image digest| A
```

The API and identity provider bind to loopback only; PostgreSQL is not published to the host in the fresh configuration. See [architecture details](docs/architecture.md).

## Quick start (Windows PowerShell)

Prerequisites: Git, Python 3.12 and a running Docker Desktop with Linux containers and Compose. No Azure subscription or paid cloud infrastructure is required. Ports 8001 and 8081 must be available.

```powershell
git clone https://github.com/oscar-ramos-ezequiel/fintech-api-integration-lab.git
cd fintech-api-integration-lab
python scripts/setup_fresh.py
docker compose --env-file .env.fresh -f compose.fresh.yaml -p fintech-fresh config --quiet
docker compose --env-file .env.fresh -f compose.fresh.yaml -p fintech-fresh up -d
```

If `python` is not on PATH, use your Python 3.12 executable (for example `py -3.12` on Windows). The setup and verification scripts use only Python's standard library. The setup script generates four random credentials in `.env.fresh` and preserves an existing file. Never commit or share this file. The published API image is pinned by digest in `compose.fresh.yaml`; the database and identity provider initialize on first start.

Check readiness:

```powershell
Invoke-RestMethod http://127.0.0.1:8001/ready
```

Keycloak's initial startup can take around two minutes or longer, depending on the machine. A temporary HTTP 503 is expected while its JWKS endpoint is unavailable. Check logs if readiness does not recover:

```powershell
docker compose --env-file .env.fresh -f compose.fresh.yaml -p fintech-fresh logs --tail 30 keycloak
```

After readiness reports `ready`, run:

```powershell
python scripts/verify_fresh.py
```

This performs ten real integration checks and creates **one synthetic invoice per successful run**. The first run starts with three seeded invoices. Repeated runs increment the count; use a read-only request if no write is desired.

- Swagger UI: http://127.0.0.1:8001/docs
- OpenAPI schema: http://127.0.0.1:8001/openapi.json
- Keycloak admin console: http://localhost:8081/admin/ (local `lab-admin` credentials in `.env.fresh`)

## API contract

| Method | Path | Authorization | Success |
| --- | --- | --- | --- |
| GET | `/` | None | 200 |
| GET | `/health` | None | 200 |
| GET | `/ready` | None | 200 (503 if dependencies unavailable) |
| GET | `/invoices` | `invoice:read` | 200 |
| POST | `/invoices` | `invoice:write` | 201 |

Read-only client: `fintech-api-client`. Read/write client: `fintech-api-writer`. Both use confidential service accounts and the audience `fintech-api`. See the [integration guide](docs/integration-guide.md) for examples and the [onboarding guide](docs/customer-onboarding.md) for a customer-facing walkthrough.

## Tests and delivery

To run the isolated automated API suite from source (a separate environment from the deployed image):

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m pip check
.\.venv\Scripts\python.exe -m unittest -v test_api
```

GitHub Actions runs the tests and builds Docker on pushes and pull requests to `main`. After a successful CI job, a separate publishing job on `main` pushes a commit-SHA-tagged image to GHCR using the job-scoped `GITHUB_TOKEN` with `packages: write`. Pull requests do not publish. This is continuous delivery of an image, not automated cloud deployment.

Registry: `ghcr.io/oscar-ramos-ezequiel/fintech-api-integration-lab`.

### Recorded validation (3 December 2026)

- 13/13 automated API tests passed locally; GitHub Actions test/build and image publishing jobs succeeded.
- GHCR image downloaded and independently started; `/health` returned healthy.
- 10/10 real integration checks passed in a new Compose environment, with actual Keycloak and PostgreSQL.
- Fresh data persisted after container recreation (4 invoices); both OAuth clients authenticated again.
- Original environment remained unchanged (5 invoices, EUR 13,350.00).

See [validation evidence](docs/validation.md) and [incident reports](docs/incident-reports.md).

## Repository map

```text
main.py, database.py, models.py, security.py, observability.py
fintech_sdk.py, test_api.py, requirements.txt, Dockerfile
compose.yaml                 # original lab; external volumes required
compose.fresh.yaml           # recommended independent installation
bootstrap/                   # SQL seed and realm template
scripts/                     # credential generation and verification
.github/workflows/ci.yml     # CI and GHCR delivery
docs/                        # architecture, integration, onboarding, incidents
```

## Stop and restart

```powershell
docker compose --env-file .env.fresh -f compose.fresh.yaml -p fintech-fresh down
```

Use the same `up -d` command to restart. Do not add `-v` unless you deliberately want to destroy the fresh lab's stored data and identity configuration. Keep `.env.fresh` with its corresponding volumes; regenerating it alone will not rotate stored credentials.

## Scope and limitations

Local development only: HTTP on loopback, Keycloak development mode with H2, synthetic records, no production SLA or real financial processing. JWT validation uses cached public keys, so a warm cache can affect outage behaviour. Readiness checks database connectivity and JWKS availability, not every business operation. Production work would require TLS, durable production-grade identity storage, secret management, network controls, least-privilege database accounts, migrations, monitoring, backups/restore tests, idempotency and appropriate financial precision handling. Azure was intentionally not deployed to avoid paid infrastructure.
