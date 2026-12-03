"""Read-only integration checks plus one synthetic write in the fresh lab."""
from pathlib import Path
import base64
import json
from urllib.request import Request, urlopen, build_opener, ProxyHandler
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from uuid import uuid4

ROOT = Path(__file__).resolve().parents[1]
API = "http://127.0.0.1:8001"
TOKEN = "http://localhost:8081/realms/fintech-lab/protocol/openid-connect/token"
OPENER = build_opener(ProxyHandler({}))


def request(url, method="GET", headers=None, data=None):
    req = Request(url, data=data, headers=headers or {}, method=method)
    try:
        with OPENER.open(req, timeout=15) as response:
            return response.status, json.loads(response.read())
    except HTTPError as exc:
        return exc.code, None
    except URLError as exc:
        raise SystemExit("Connection failed; check fresh services and ports.") from exc


def expect(label, actual, expected):
    if actual != expected:
        raise SystemExit(f"FAIL: {label}: expected {expected}, got {actual}")
    print(f"PASS: {label} ({actual})")


def token(client, secret):
    auth = base64.b64encode(f"{client}:{secret}".encode()).decode()
    status, body = request(TOKEN, "POST", {
        "Authorization": f"Basic {auth}",
        "Content-Type": "application/x-www-form-urlencoded",
    }, urlencode({"grant_type": "client_credentials"}).encode())
    expect(f"{client} authentication", status, 200)
    return body["access_token"]


def main():
    values = dict(line.split("=", 1) for line in (ROOT / ".env.fresh").read_text().splitlines()
                  if line and not line.startswith("#"))
    for path in ("/health", "/ready"):
        expect(path, request(API + path)[0], 200)
    expect("Missing token", request(API + "/invoices")[0], 401)
    reader = {"Authorization": "Bearer " + token("fintech-api-client", values["FRESH_READER_SECRET"])}
    writer = {"Authorization": "Bearer " + token("fintech-api-writer", values["FRESH_WRITER_SECRET"])}
    status, before = request(API + "/invoices", headers=reader)
    expect("Reader GET invoices", status, 200)
    payload = json.dumps({"customer": "Fresh smoke " + uuid4().hex[:8], "amount": 10.25,
                          "currency": "EUR"}).encode()
    expect("Reader POST denied", request(API + "/invoices", "POST", {
        **reader, "Content-Type": "application/json"}, payload)[0], 403)
    status, created = request(API + "/invoices", "POST", {
        **writer, "Content-Type": "application/json"}, payload)
    expect("Writer POST invoice", status, 201)
    status, after = request(API + "/invoices", headers=reader)
    expect("Reader GET after write", status, 200)
    if len(after) != len(before) + 1 or not any(row["id"] == created["id"] for row in after):
        raise SystemExit("FAIL: invoice persistence/count check")
    print(f"PASS: fresh database count {len(before)} -> {len(after)}")
    print("Fresh deployment integration checks passed. No tokens printed.")


if __name__ == "__main__":
    main()
