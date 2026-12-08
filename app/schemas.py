from datetime import datetime
from decimal import Decimal
from enum import Enum
from typing import Annotated, Optional

from pydantic import BaseModel, ConfigDict, Field, PlainSerializer, field_validator
from pydantic.alias_generators import to_camel

MIN_AMOUNT = Decimal("10")
MAX_AMOUNT = Decimal("1000")

# Decimal in Python, plain JSON number in responses.
Money = Annotated[Decimal, PlainSerializer(float, return_type=float, when_used="json")]


class CamelModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)


class TransferStatus(str, Enum):
    PENDING = "PENDING"
    PAID = "PAID"
    FAILED = "FAILED"
    CANCELLED = "CANCELLED"

class CreateTransferRequest(CamelModel):
    customer_id: int = Field(gt=0)
    recipient_id: int = Field(gt=0)
    amount: Decimal

    @field_validator("amount")
    @classmethod
    def validate_amount(cls, v: Decimal) -> Decimal:
        if v.as_tuple().exponent < -2:
            raise ValueError("must have at most 2 decimal places")
        if not (MIN_AMOUNT <= v <= MAX_AMOUNT):
            raise ValueError(f"must be between {MIN_AMOUNT} and {MAX_AMOUNT}")
        return v

class TransferResponse(CamelModel):
    id: int
    customer_id: int
    recipient_id: int
    amount: Money
    fee: Money
    total: Money
    status: TransferStatus
    created_at: datetime


class StalePendingTransferResponse(CamelModel):
    id: int
    customer: str
    recipient: str
    amount: Money
    total: Money
    created_at: datetime


class CustomerMonthlyTotalsResponse(CamelModel):
    id: int
    full_name: str
    total_amount: Money
    total_fees: Money


class CustomerWithoutTransfersResponse(CamelModel):
    id: int
    full_name: str
    email: Optional[str] = None


class HealthResponse(BaseModel):
    status: str


class ErrorResponse(BaseModel):
    error: str