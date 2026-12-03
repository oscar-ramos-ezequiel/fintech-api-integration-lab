"""Offline API regression tests. No real credentials or external services needed."""
import os
import time
import unittest
from types import SimpleNamespace
from unittest.mock import MagicMock, patch
from uuid import UUID

import httpx
import jwt
from cryptography.hazmat.primitives.asymmetric import rsa
from jwt.exceptions import PyJWKClientConnectionError
from sqlalchemy.exc import OperationalError

# The database engine is constructed at import time, but never connects here.
with patch.dict(os.environ, {"POSTGRES_PASSWORD": "test-only"}):
    import main
    import security
    from database import get_db


class ApiTests(unittest.IsolatedAsyncioTestCase):
    @classmethod
    def setUpClass(cls):
        cls.key = rsa.generate_private_key(public_exponent=65537, key_size=2048)

    async def asyncSetUp(self):
        self.db = MagicMock()
        self.db.scalars.return_value.all.return_value = [
            SimpleNamespace(id=1, customer="Test Bank", amount=100,
                            currency="EUR", status="pending")
        ]
        self.db.refresh.side_effect = lambda invoice: setattr(invoice, "id", 2)
        main.app.dependency_overrides[get_db] = lambda: self.db
        self.addCleanup(main.app.dependency_overrides.pop, get_db, None)
        self.jwks = self.enterContext(patch.object(
            security.jwks_client, "get_signing_key_from_jwt",
            return_value=SimpleNamespace(key=self.key.public_key()),
        ))
        self.client = await self.enterAsyncContext(httpx.AsyncClient(
            transport=httpx.ASGITransport(app=main.app),
            base_url="http://testserver",
        ))

    def token(self, roles=("invoice:read",), **claims):
        now = int(time.time())
        payload = {"sub": "test-client", "iss": security.ISSUER,
                   "aud": security.AUDIENCE, "iat": now, "exp": now + 300,
                   "realm_access": {"roles": list(roles)}}
        payload.update(claims)
        return jwt.encode(payload, self.key, algorithm="RS256", headers={"kid": "test"})

    def auth(self, **kwargs):
        return {"Authorization": "Bearer " + self.token(**kwargs)}

    async def test_health_and_request_ids(self):
        first = await self.client.get("/health")
        second = await self.client.get("/health")
        self.assertEqual(first.status_code, 200)
        self.assertEqual(first.json(), {"status": "healthy"})
        UUID(first.headers["X-Request-ID"])
        self.assertNotEqual(first.headers["X-Request-ID"], second.headers["X-Request-ID"])

    async def test_missing_token(self):
        r = await self.client.get("/invoices")
        self.assertEqual(r.status_code, 401)
        self.assertEqual(r.json()["detail"], "Missing access token")
        self.db.scalars.assert_not_called()

    async def test_reader_get(self):
        r = await self.client.get("/invoices", headers=self.auth())
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.json()[0]["customer"], "Test Bank")

    async def test_tampered_signature(self):
        h, p, s = self.token().split(".")
        s = ("B" if s[0] == "A" else "A") + s[1:]
        r = await self.client.get("/invoices", headers={"Authorization": "Bearer " + ".".join((h, p, s))})
        self.assertEqual(r.status_code, 401)

    async def test_expired_token(self):
        r = await self.client.get("/invoices", headers=self.auth(exp=int(time.time()) - 60))
        self.assertEqual(r.status_code, 401)

    async def test_wrong_audience(self):
        r = await self.client.get("/invoices", headers=self.auth(aud="other-service"))
        self.assertEqual(r.status_code, 401)

    async def test_reader_cannot_write(self):
        r = await self.client.post("/invoices", headers=self.auth(), json={"customer": "Test Bank", "amount": 100})
        self.assertEqual(r.status_code, 403)
        self.db.add.assert_not_called()

    async def test_invalid_amount(self):
        r = await self.client.post("/invoices", headers=self.auth(roles=("invoice:write",)), json={"customer": "Test Bank", "amount": -500})
        self.assertEqual(r.status_code, 422)
        self.db.add.assert_not_called()
        self.db.commit.assert_not_called()

    async def test_writer_create(self):
        r = await self.client.post("/invoices", headers=self.auth(roles=("invoice:write",)), json={"customer": "Test Bank", "amount": 100})
        self.assertEqual(r.status_code, 201)
        self.assertEqual(r.json()["status"], "pending")
        self.db.add.assert_called_once()
        self.db.commit.assert_called_once()

    async def test_jwks_outage(self):
        self.jwks.side_effect = PyJWKClientConnectionError("Simulated outage")
        r = await self.client.get("/invoices", headers=self.auth())
        self.assertEqual(r.status_code, 503)
        self.assertEqual(r.json()["detail"], "Identity provider unavailable")

    async def test_ready(self):
        with patch.object(main.engine, "connect", return_value=MagicMock()), patch.object(main.httpx, "get") as get:
            get.return_value.json.return_value = {"keys": [{"kid": "test"}]}
            r = await self.client.get("/ready")
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.json()["status"], "ready")

    async def test_database_outage(self):
        with patch.object(main.engine, "connect", side_effect=OperationalError("SELECT 1", {}, Exception("Simulated outage"))), patch.object(main.httpx, "get") as get:
            get.return_value.json.return_value = {"keys": [{"kid": "test"}]}
            r = await self.client.get("/ready")
        self.assertEqual(r.status_code, 503)
        self.assertEqual(r.json()["services"], {"database": "unavailable", "identity_provider": "available"})

    async def test_identity_provider_outage(self):
        with patch.object(main.engine, "connect", return_value=MagicMock()), patch.object(main.httpx, "get", side_effect=httpx.ConnectError("Simulated outage")):
            r = await self.client.get("/ready")
            h = await self.client.get("/health")
        self.assertEqual(r.status_code, 503)
        self.assertEqual(r.json()["services"], {"database": "available", "identity_provider": "unavailable"})
        self.assertEqual(h.status_code, 200)


if __name__ == "__main__":
    unittest.main(verbosity=2)
