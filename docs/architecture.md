# Architecture and design decisions

## Runtime boundaries

```mermaid
sequenceDiagram
    participant C as Service client
    participant K as Keycloak (8081)
    participant A as FastAPI (8001)
    participant D as PostgreSQL (internal)
    C->>K: POST token (Basic auth, client_credentials)
    K-->>C: Signed RS256 access token
    C->>A: GET /invoices (Bearer token)
    opt Public signing key not cached
        A->>K: GET JWKS (internal Docker DNS)
        K-->>A: Public keys
    end
    A->>A: Validate signature, exp, iss, aud, sub and read role
    A->>D: SELECT invoices
    D-->>A: Rows
    A-->>C: 200 JSON + X-Request-ID
```

The external issuer is `http://localhost:8081/realms/fintech-lab`; the API retrieves keys over Docker DNS at `http://keycloak:8080/realms/fintech-lab/protocol/openid-connect/certs`. Keeping issuer and key retrieval addresses separate avoids requiring host-loopback routing from the API container. The configured audience is `fintech-api`.

| Boundary | Original lab | Fresh lab |
| --- | --- | --- |
| Compose project | `fintech-lab` | `fintech-fresh` |
| API host port | 8000 | 8001 |
| Keycloak host port | 8080 | 8081 |
| PostgreSQL | Loopback 5432 | Internal only |
| Data volumes | Existing external volumes | Project-scoped volumes |
| API image | Local build | GHCR digest-pinned image |

The fresh realm template defines two confidential clients with service accounts, explicitly mapped realm roles and audience. Secrets are substituted from runtime environment variables, not stored in the template. The setup script creates a local credential file without overwriting it. Docker users with access to the daemon can inspect container environment variables; this is not a production secret store.

## Delivery pipeline

```mermaid
flowchart TD
    P[Push or pull request to main] --> T[Python 3.12 / pip check / 13 API tests]
    T --> B[Docker build]
    B --> Q{Successful CI and main push or manual main run?}
    Q -->|Yes| R[Build release image with OCI source and revision labels]
    R --> G[Push SHA-tagged image to GHCR]
    Q -->|No| N[No image publication]
    G --> D[Local Compose pulls pinned digest]
```

Manual workflow dispatch also runs CI. The release image is rebuilt in the publishing job; it is not the same local build artifact transferred from the test job. The fresh Compose manifest pins the previously validated digest and does not auto-update. A maintainer must select and validate a new digest for a future release. Workflow permissions default to `contents: read`; only publishing receives `packages: write`.

## Operational behaviour

- `/health`: process liveness, independent of upstream dependencies.
- `/ready`: database connectivity (`SELECT 1`) and non-empty JWKS; returns 503 when unavailable.
- Access tokens: validated with RS256, required claims and configured issuer/audience; realm roles enforce endpoint access.
- Logs: JSON request metadata, latency, HTTP status, severity and request ID. Avoid sharing authorization headers or credentials in diagnostic evidence.
- Persistence: the database seed runs on initial database creation; Keycloak skips importing an existing realm. `down` preserves named volumes, unlike `down -v`.

## Production gaps

The lab intentionally avoids cloud charges and uses local HTTP, H2 for Keycloak and a bootstrap PostgreSQL user. A production deployment would require HTTPS, supported identity database, restricted runtime DB roles, credential rotation and a secret manager, resource limits, backups with tested restore, security and dependency scanning, monitoring and incident procedures. Financial data should use an explicitly defined decimal or minor-unit representation rather than floating-point JSON conversion. No claim of production readiness or regulatory compliance is made.
