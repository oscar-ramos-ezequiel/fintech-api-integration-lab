
from sqlalchemy import (
    Integer, String, Numeric, DateTime, Identity, func
)
from sqlalchemy.orm import mapped_column

from database import Base


class Invoice(Base):
    __tablename__ = "invoices"

    id = mapped_column(
        Integer, Identity(always=True), primary_key=True
    )

    customer = mapped_column(String(255), nullable=False)

    amount = mapped_column(Numeric(12, 2), nullable=False)

    currency = mapped_column(String(3), nullable=False)

    status = mapped_column(String(20), nullable=False)

    created_at = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False
    )
