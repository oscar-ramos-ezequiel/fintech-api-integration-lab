
import time
import uuid
import httpx

from decimal import Decimal
from fastapi import FastAPI, Depends, Request
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field
from sqlalchemy import select, text
from sqlalchemy.orm import Session
from sqlalchemy.exc import SQLAlchemyError

from database import get_db, engine
from models import Invoice
from security import (
    require_invoice_read,
    require_invoice_write,
    JWKS_URL
)
from observability import logger


app = FastAPI(
    title="FinTech Invoice API",
    description="FinTech API Integration & Technical Support Lab",
    version="1.3.0"
)


# HTTP Request Logging Middleware

@app.middleware("http")
async def request_logging(request: Request, call_next):

    request_id = str(uuid.uuid4())
    start_time = time.perf_counter()

    log_data = {
        "request_id": request_id,
        "method": request.method,
        "path": request.url.path
    }

    try:
        response = await call_next(request)

    except Exception:
        logger.error(
            "Unhandled request error",
            extra={
                **log_data,
                "status_code": 500,
                "duration_ms": round(
                    (time.perf_counter() - start_time) * 1000, 2
                )
            }
        )
        raise

    log_data["status_code"] = response.status_code
    log_data["duration_ms"] = round(
        (time.perf_counter() - start_time) * 1000, 2
    )

    if response.status_code >= 500:
        logger.error("Request completed", extra=log_data)

    elif response.status_code >= 400:
        logger.warning("Request completed", extra=log_data)

    else:
        logger.info("Request completed", extra=log_data)

    response.headers["X-Request-ID"] = request_id

    return response


# Invoice Request Schema

class InvoiceCreate(BaseModel):
    customer: str = Field(min_length=1, max_length=255)

    amount: Decimal = Field(
        gt=0, max_digits=12, decimal_places=2
    )

    currency: str = Field(
        default="EUR", pattern=r"^[A-Z]{3}$"
    )


# Invoice Serialization

def serialize_invoice(invoice):
    return {
        "id": invoice.id,
        "customer": invoice.customer,
        "amount": float(invoice.amount),
        "currency": invoice.currency,
        "status": invoice.status
    }


# Root Endpoint

@app.get("/")
def root():
    return {
        "service": "FinTech Invoice API",
        "status": "running",
        "version": "1.3.0"
    }


# Liveness Check

@app.get("/health")
def health_check():
    return {"status": "healthy"}


# Readiness Check

@app.get("/ready")
def readiness_check():

    services = {
        "database": "unavailable",
        "identity_provider": "unavailable"
    }

    try:
        with engine.connect() as connection:
            connection.execute(text("SELECT 1"))

        services["database"] = "available"

    except SQLAlchemyError:
        pass

    try:
        response = httpx.get(
            JWKS_URL,
            timeout=5.0
        )

        response.raise_for_status()
        data = response.json()

        if isinstance(data, dict) and data.get("keys"):
            services["identity_provider"] = "available"

    except (httpx.HTTPError, ValueError):
        pass

    ready = all(
        status == "available"
        for status in services.values()
    )

    return JSONResponse(
        status_code=200 if ready else 503,
        content={
            "status": "ready" if ready else "not_ready",
            "services": services
        }
    )


# Read Invoices

@app.get("/invoices")
def get_invoices(
    claims: dict = Depends(require_invoice_read),
    db: Session = Depends(get_db)
):
    invoices = db.scalars(
        select(Invoice).order_by(Invoice.id)
    ).all()

    return [
        serialize_invoice(invoice)
        for invoice in invoices
    ]


# Create Invoice

@app.post("/invoices", status_code=201)
def create_invoice(
    invoice: InvoiceCreate,
    claims: dict = Depends(require_invoice_write),
    db: Session = Depends(get_db)
):
    new_invoice = Invoice(
        customer=invoice.customer,
        amount=invoice.amount,
        currency=invoice.currency,
        status="pending"
    )

    db.add(new_invoice)
    db.commit()
    db.refresh(new_invoice)

    return serialize_invoice(new_invoice)
