import os
import jwt
from jwt import PyJWKClient
from jwt.exceptions import PyJWTError, PyJWKClientConnectionError
from fastapi import Depends, HTTPException
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials


ISSUER = os.getenv(
    "KEYCLOAK_ISSUER", "http://localhost:8080/realms/fintech-lab"
)
AUDIENCE = os.getenv("KEYCLOAK_AUDIENCE", "fintech-api")
JWKS_URL = os.getenv(
    "KEYCLOAK_JWKS_URL", f"{ISSUER}/protocol/openid-connect/certs"
)

jwks_client = PyJWKClient(JWKS_URL, timeout=5)
security = HTTPBearer(auto_error=False)


def validate_token(
    credentials: HTTPAuthorizationCredentials = Depends(security)
):
    if credentials is None:
        raise HTTPException(
            status_code=401,
            detail="Missing access token",
            headers={"WWW-Authenticate": "Bearer"}
        )

    token = credentials.credentials

    try:
        signing_key = jwks_client.get_signing_key_from_jwt(token)
        claims = jwt.decode(
            token,
            signing_key.key,
            algorithms=["RS256"],
            audience=AUDIENCE,
            issuer=ISSUER,
            options={"require": ["exp", "iss", "aud", "sub"]}
        )
        return claims

    except PyJWKClientConnectionError:
        raise HTTPException(
            status_code=503, detail="Identity provider unavailable"
        )

    except PyJWTError:
        raise HTTPException(
            status_code=401,
            detail="Invalid or expired access token",
            headers={"WWW-Authenticate": "Bearer"}
        )


def require_invoice_read(claims: dict = Depends(validate_token)):
    roles = claims.get("realm_access", {}).get("roles", [])
    if "invoice:read" not in roles:
        raise HTTPException(
            status_code=403, detail="Missing required role: invoice:read"
        )
    return claims


def require_invoice_write(claims: dict = Depends(validate_token)):
    roles = claims.get("realm_access", {}).get("roles", [])
    if "invoice:write" not in roles:
        raise HTTPException(
            status_code=403, detail="Missing required role: invoice:write"
        )
    return claims
