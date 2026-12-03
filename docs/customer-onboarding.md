# Customer onboarding — sandbox integration

**Audience:** integration developers, technical consultants and support engineers. This guide describes a simulated local sandbox, not an externally hosted service.

## 1. Kickoff and prerequisites

Confirm the integration objective (read invoices or create invoices), the owning technical contact, local Docker and Python availability, available host ports 8001/8081 and permission to use synthetic data. Follow the [quick start](../README.md) to create the sandbox. Never provide actual customer records or payment information.

## 2. Access provisioning

Run `python scripts/setup_fresh.py` once. The generated `.env.fresh` contains separate local credentials for the database, administrator, Reader and Writer. The client IDs and endpoint URLs are documented in the [technical integration guide](integration-guide.md). Use Reader by default; grant Writer access only to integrations that need invoice creation. No credentials are exchanged in this simulated onboarding.

## 3. Connectivity and authentication

Start the fresh Compose project and verify `/ready` returns 200. During initial identity startup a temporary 503 can occur. Obtain a Reader token and call `GET /invoices`; expect 200. An unauthenticated GET must return 401. Use local Postman or the Python SDK. Keep token and secret values out of screenshots and exports.

## 4. Acceptance criteria

| Check | Expected outcome |
| --- | --- |
| Sandbox dependencies | `/ready` returns 200 |
| Reader obtains token | Token endpoint 200 |
| Reader lists invoices | GET 200 |
| Reader attempts write | POST 403, no invoice created |
| Writer obtains token | Token endpoint 200 |
| Writer creates synthetic invoice | POST 201 |
| Reader retrieves the created invoice | GET 200, new ID present |
| Missing token | GET 401 |
| Invalid amount | POST 422 (with valid Writer authorization) |
| Support evidence | Request ID, UTC time and sanitized response recorded |

The included `scripts/verify_fresh.py` automates ten checks, including one synthetic write. Invalid amount is additionally covered by the isolated automated API suite and prior manual tests; it is not part of this script. Obtain stakeholder agreement before declaring onboarding complete.

## 5. Support handover

Provide the endpoint reference, credential-handling instructions, expected HTTP responses, operational limitations and escalation checklist. A useful support ticket includes:

```text
Environment: fintech-fresh (local sandbox)
Time (UTC):
Request method and path:
HTTP status:
X-Request-ID:
Expected versus observed behaviour:
Sanitized error / reproduction steps:
Health and readiness results:
```

For 401/403 start with authentication/authorization diagnosis; for 422 correct input; for 503 check readiness and the identity/database services. Never attach credentials, tokens, populated environment files, private keys or database dumps. Refer to [incident reports](incident-reports.md) for examples.

## 6. Exit criteria and next steps

An integration is ready for local demonstration when acceptance criteria are met, the technical owner can reproduce the flow, and operational constraints are understood. Stop the sandbox with Compose `down` when not needed, preserving its volumes. A real production onboarding would additionally require approved secure credential delivery and rotation, TLS, contractual SLAs, compliance review, monitoring and deployment governance. These are outside this portfolio lab's scope.
