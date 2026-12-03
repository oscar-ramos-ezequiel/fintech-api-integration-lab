# Validation record

Recorded local and GitHub workflow results reported during the lab on 3 December 2026. All data is synthetic. This is a summary of observed outputs, not a fresh independent execution of the entire project.

| Validation | Recorded result |
| --- | --- |
| Automated API suite | 13/13 passed locally (1.223 s) |
| Initial CI run | Success; commit `84c11ae`, workflow 38 s |
| CI/CD with GHCR | Both test-and-build and publish-image succeeded; commit `a175f07` |
| GHCR pull and standalone smoke test | Image downloaded, `/health` healthy, temporary container removed |
| Fresh deployment | PostgreSQL initialized, realm imported, readiness 200 |
| Fresh integration script | 10/10 checks passed, 3 to 4 invoices |
| Original environment integrity | 5 invoices, EUR 13,350.00 |
| Fresh environment after recreation | 4 invoices, realm import skipped because existing, readiness 200 |
| Fresh OAuth after recreation | Reader and Writer authentication 200 |

## Validated image

- Tag: `sha-a175f07af58f1d6d69e4824ac18ba8b6cf5f2a85`
- Digest: `sha256:d9bb0d1f4b3c101a7d8faf4aa5ffd98d5f73c3b2f71d1ac93c0c7f15375173f9`

The fresh Compose deployment uses this digest, not a mutable latest tag.

## Automated vs. real integration tests

The 13 automated tests exercise real API application logic with simulated database/JWKS boundaries and temporary signing keys. Coverage includes valid read/write, missing/expired/tampered/wrong-audience token, forbidden write, invalid amount, JWKS outage, readiness (healthy/database outage/identity outage), and liveness/request identifiers. No coverage percentage is claimed.

The fresh script uses actual running services and verifies health, readiness, missing token, two client authentications, authorized read, forbidden write, authorized write, read after write and row count/ID verification. It creates a new synthetic invoice each run.

## Startup incident observation

During the first fresh installation, readiness returned 503 with database available and identity provider unavailable. Keycloak logs later confirmed successful realm import and startup; the JWKS endpoint returned RS256 and RSA-OAEP keys and readiness recovered. Initial augmentation took 42.164 s and subsequent JVM startup reported 69.266 s. After recreation, augmentation took 38.046 s and JVM startup 33.165 s; the existing realm import was skipped. The correct response was to inspect startup logs and recheck readiness, rather than delete persistent volumes or rotate credentials.

## Not validated

No live Azure deployment, production performance benchmark, full security audit, disaster recovery exercise, or production compliance certification is claimed. The incident reports describe prior manual and fault-injection tests; they are separate from CI test counts.
