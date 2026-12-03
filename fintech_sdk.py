
import os
import httpx
import json
import time


class FinTechClient:

    def __init__(self, client_id, client_secret):
        self.client_id = client_id
        self.client_secret = client_secret
        self.base_url = "http://127.0.0.1:8000"

        self.token_url = (
            "http://localhost:8080/realms/fintech-lab/"
            "protocol/openid-connect/token"
        )

        self.access_token = None
        self.token_expires_at = 0

    def get_access_token(self):

        if (
            self.access_token
            and time.monotonic() < self.token_expires_at
        ):
            print("Using cached access token")
            return self.access_token

        print("Requesting new access token")

        requested_at = time.monotonic()

        response = httpx.post(
            self.token_url,
            data={"grant_type": "client_credentials"},
            auth=(self.client_id, self.client_secret),
            timeout=10.0
        )

        response.raise_for_status()

        token_data = response.json()

        self.access_token = token_data["access_token"]

        self.token_expires_at = (
            requested_at
            + max(0, token_data["expires_in"] - 30)
        )

        return self.access_token

    def get_invoices(self):
        token = self.get_access_token()

        response = httpx.get(
            f"{self.base_url}/invoices",
            headers={"Authorization": f"Bearer {token}"},
            timeout=10.0
        )

        response.raise_for_status()
        return response.json()

    def create_invoice(self, customer, amount, currency="EUR"):
        token = self.get_access_token()

        response = httpx.post(
            f"{self.base_url}/invoices",
            headers={"Authorization": f"Bearer {token}"},
            json={
                "customer": customer,
                "amount": amount,
                "currency": currency
            },
            timeout=10.0
        )

        response.raise_for_status()
        return response.json()


if __name__ == "__main__":

    secret = os.getenv("FINTECH_CLIENT_SECRET")

    if not secret:
        raise SystemExit("Missing client secret")

    client = FinTechClient(
        client_id="fintech-api-client",
        client_secret=secret
    )

    try:
        invoices = client.get_invoices()

        print("API integration successful")
        print("Total invoices:", len(invoices))
        print(json.dumps(invoices, indent=4))

    except httpx.HTTPStatusError as error:
        raise SystemExit(
            f"HTTP error: {error.response.status_code}"
        )

    except httpx.RequestError:
        raise SystemExit("Service connection failed")
