from datetime import date
from decimal import Decimal
from typing import Any

from pydantic import BaseModel, ConfigDict, Field, ValidationError, field_validator

from app.core.logger import get_logger


logger = get_logger(__name__)


class LoggedBaseModel(BaseModel):
    def __init__(self, **data: Any) -> None:
        try:
            super().__init__(**data)
        except ValidationError:
            logger.warning("Validation error in %s", self.__class__.__name__, exc_info=True)
            raise


class OrderOut(LoggedBaseModel):
    model_config = ConfigDict(from_attributes=True)

    orderNumber: int
    orderDate: date
    requiredDate: date
    shippedDate: date | None = None
    status: str
    comments: str | None = None
    customerNumber: int


class PaymentOut(LoggedBaseModel):
    model_config = ConfigDict(from_attributes=True)

    customerNumber: int
    checkNumber: str
    paymentDate: date
    amount: Decimal


class CustomerBase(LoggedBaseModel):
    customerName: str = Field(..., min_length=1, max_length=50)
    contactLastName: str = Field(..., min_length=1, max_length=50)
    contactFirstName: str = Field(..., min_length=1, max_length=50)
    phone: str = Field(..., min_length=1, max_length=50)
    addressLine1: str = Field(..., min_length=1, max_length=50)
    addressLine2: str | None = Field(default=None, max_length=50)
    city: str = Field(..., min_length=1, max_length=50)
    state: str | None = Field(default=None, max_length=50)
    postalCode: str | None = Field(default=None, max_length=15)
    country: str = Field(..., min_length=1, max_length=50)
    salesRepEmployeeNumber: int | None = None
    creditLimit: Decimal | None = Field(default=None, max_digits=10, decimal_places=2)

    @field_validator(
        "customerName",
        "contactLastName",
        "contactFirstName",
        "phone",
        "addressLine1",
        "city",
        "country",
    )
    @classmethod
    def required_strings_must_not_be_blank(cls, value: str) -> str:
        if not value.strip():
            logger.warning("Validation error: blank required string in customer payload")
            raise ValueError("must not be blank")
        return value


class CustomerCreate(CustomerBase):
    customerNumber: int | None = None


class CustomerUpdate(LoggedBaseModel):
    customerName: str | None = Field(default=None, min_length=1, max_length=50)
    contactLastName: str | None = Field(default=None, min_length=1, max_length=50)
    contactFirstName: str | None = Field(default=None, min_length=1, max_length=50)
    phone: str | None = Field(default=None, min_length=1, max_length=50)
    addressLine1: str | None = Field(default=None, min_length=1, max_length=50)
    addressLine2: str | None = Field(default=None, max_length=50)
    city: str | None = Field(default=None, min_length=1, max_length=50)
    state: str | None = Field(default=None, max_length=50)
    postalCode: str | None = Field(default=None, max_length=15)
    country: str | None = Field(default=None, min_length=1, max_length=50)
    salesRepEmployeeNumber: int | None = None
    creditLimit: Decimal | None = Field(default=None, max_digits=10, decimal_places=2)

    @field_validator(
        "customerName",
        "contactLastName",
        "contactFirstName",
        "phone",
        "addressLine1",
        "city",
        "country",
    )
    @classmethod
    def optional_strings_must_not_be_blank(cls, value: str | None) -> str | None:
        if value is not None and not value.strip():
            logger.warning("Validation error: blank optional string in customer update")
            raise ValueError("must not be blank")
        return value


class CustomerOut(CustomerBase):
    model_config = ConfigDict(from_attributes=True)

    customerNumber: int
    orders: list[OrderOut] = Field(default_factory=list)
    payments: list[PaymentOut] = Field(default_factory=list)
