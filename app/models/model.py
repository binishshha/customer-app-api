from datetime import date

from sqlalchemy import Date, ForeignKey, Integer, Numeric, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.database import Base


class Customer(Base):
    __tablename__ = "customers"

    customerNumber: Mapped[int] = mapped_column(Integer, primary_key=True)
    customerName: Mapped[str] = mapped_column(String(50), nullable=False)
    contactLastName: Mapped[str] = mapped_column(String(50), nullable=False)
    contactFirstName: Mapped[str] = mapped_column(String(50), nullable=False)
    phone: Mapped[str] = mapped_column(String(50), nullable=False)
    addressLine1: Mapped[str] = mapped_column(String(50), nullable=False)
    addressLine2: Mapped[str | None] = mapped_column(String(50))
    city: Mapped[str] = mapped_column(String(50), nullable=False)
    state: Mapped[str | None] = mapped_column(String(50))
    postalCode: Mapped[str | None] = mapped_column(String(15))
    country: Mapped[str] = mapped_column(String(50), nullable=False)
    salesRepEmployeeNumber: Mapped[int | None] = mapped_column(
        Integer, ForeignKey("employees.employeeNumber")
    )
    creditLimit: Mapped[float | None] = mapped_column(Numeric(10, 2))

    orders: Mapped[list["Order"]] = relationship(
        back_populates="customer", passive_deletes=True
    )
    payments: Mapped[list["Payment"]] = relationship(
        back_populates="customer", passive_deletes=True
    )


class Order(Base):
    __tablename__ = "orders"

    orderNumber: Mapped[int] = mapped_column(Integer, primary_key=True)
    orderDate: Mapped[date] = mapped_column(Date, nullable=False)
    requiredDate: Mapped[date] = mapped_column(Date, nullable=False)
    shippedDate: Mapped[date | None] = mapped_column(Date)
    status: Mapped[str] = mapped_column(String(15), nullable=False)
    comments: Mapped[str | None] = mapped_column(Text)
    customerNumber: Mapped[int] = mapped_column(
        Integer, ForeignKey("customers.customerNumber"), nullable=False
    )

    customer: Mapped[Customer] = relationship(back_populates="orders")


class Payment(Base):
    __tablename__ = "payments"

    customerNumber: Mapped[int] = mapped_column(
        Integer, ForeignKey("customers.customerNumber"), primary_key=True
    )
    checkNumber: Mapped[str] = mapped_column(String(50), primary_key=True)
    paymentDate: Mapped[date] = mapped_column(Date, nullable=False)
    amount: Mapped[float] = mapped_column(Numeric(10, 2), nullable=False)

    customer: Mapped[Customer] = relationship(back_populates="payments")
