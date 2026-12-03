# Technical Incident Reports

FinTech API Integration & Technical Support Lab

## INC-001 — OAuth 2.0 Authentication Failure

### Symptoms
- HTTP 401 Unauthorized
- OAuth error: `unauthorized_client`
- Invalid client or invalid client credentials

### Root Cause
Incorrect OAuth client credentials were loaded into the SDK execution environment. The Reader and Writer initially shared the same secret value in their environment variables.

### Resolution
- Identified the failing OAuth token endpoint.
- Separated Reader and Writer credentials.
- Loaded the correct client secrets through environment variables.
- Validated authentication against the token endpoint.

### Validation
- Successful access token retrieval.
- Successful invoice retrieval.
- Successful invoice creation through the Python SDK.

### Preventive Actions
- Maintain separate environment variables for each client.
- Never expose credentials in source code or logs.
- Rotate exposed credentials.
- Validate authentication before testing business operations.

## INC-002 — Missing Database Environment Variable

### Symptoms
- FastAPI startup failure.
- `KeyError: POSTGRES_PASSWORD`

### Root Cause
The required database environment variable was missing from the PowerShell session running Uvicorn.

### Resolution
- Identified the missing variable from the Python traceback.
- Loaded the database password using a masked PowerShell prompt.
- Restarted the application.

### Validation
- Successful FastAPI application startup.
- Successful invoice retrieval after service recovery.

### Preventive Actions
- Document required environment variables.
- Introduce standardized deployment configuration.
- Implement startup configuration validation.

## INC-003 — Identity Provider Outage

### Incident Type
Controlled service outage simulation.

### Symptoms
- HTTP 503 Service Unavailable
- Identity provider unavailable
- Initial SDK connection failure during service recovery

### Root Cause
Keycloak was intentionally stopped while the API required access to the JWKS endpoint. A running Docker container does not necessarily indicate application readiness.

### Resolution
- Identified the unavailable dependency.
- Restarted the Keycloak Docker container.
- Inspected container startup logs.
- Confirmed that Keycloak had started and was listening on port 8080.
- Executed an end-to-end SDK integration test.

### Validation
- Keycloak startup completed in 54.462 seconds, according to its startup log.
- OAuth authentication restored.
- Five invoices successfully retrieved.

### Preventive Actions
- Implement dependency readiness checks.
- Distinguish container status from application readiness.
- Monitor identity provider availability.
- Account for JWKS caching when diagnosing identity provider outages.

## Security and Observability Validation

| Test | Expected HTTP Status | Result |
|---|---|---|
| Valid access token | 200 | PASS |
| Authorized invoice creation | 201 | PASS |
| Insufficient permissions | 403 | PASS |
| Missing access token | 401 | PASS |
| Tampered JWT | 401 | PASS |
| Expired JWT | 401 | PASS |
| Invalid audience | 401 | PASS |
| Invalid invoice payload | 422 | PASS |
| Identity provider outage | 503 | PASS |
| Healthy dependencies | 200 | PASS |
| Simulated database failure | 503 | PASS |
| Simulated identity provider failure | 503 | PASS |
| Application liveness | 200 | PASS |

The database and identity provider readiness failure tests used fault injection. The identity provider outage test used an actual controlled container stop in the local lab. These are recorded manual test results, not an automated CI test suite.

## Data Integrity

Following the integration and negative testing scenarios:

- Total invoices: 5
- Total invoice amount: EUR 13,350.00
- Invalid invoice requests were rejected.
- Invoice count and total amount remained unchanged after invalid payload tests.

## Observability Capabilities

- Structured JSON logging
- Unique request identifiers
- Request ID correlation
- HTTP request processing time measurement
- INFO, WARNING and ERROR severity levels
- Liveness endpoint: `/health`
- Dependency readiness endpoint: `/ready`

## Environment Disclaimer

All incidents and security tests were conducted in a local simulated FinTech environment using synthetic data. No production systems or real customer financial data were involved.
