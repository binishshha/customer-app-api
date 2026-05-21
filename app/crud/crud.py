from sqlalchemy import func, select, text
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session, selectinload

from app.core.logger import get_logger
from app.models import model
from app.schemas import schema


logger = get_logger(__name__)


def _count_table(db: Session, table_name: str) -> int:
    logger.info("Count query started: table=%s", table_name)
    try:
        count = db.scalar(text(f'SELECT COUNT(*) FROM "{table_name}"'))
        total = int(count or 0)
        logger.info("Count query completed: table=%s total=%s", table_name, total)
        return total
    except SQLAlchemyError:
        logger.error("Count query failed: table=%s", table_name, exc_info=True)
        raise


def get_customers_count(db: Session) -> int:
    return _count_table(db, "customers")


def get_orders_count(db: Session) -> int:
    return _count_table(db, "orders")


def get_products_count(db: Session) -> int:
    return _count_table(db, "products")


def get_employees_count(db: Session) -> int:
    return _count_table(db, "employees")


def get_offices_count(db: Session) -> int:
    return _count_table(db, "offices")


def get_payments_count(db: Session) -> int:
    return _count_table(db, "payments")


def get_orderdetails_count(db: Session) -> int:
    return _count_table(db, "orderdetails")


def get_productlines_count(db: Session) -> int:
    return _count_table(db, "productlines")


def _next_customer_number(db: Session) -> int:
    logger.info("Read query: finding next customer number")
    try:
        next_number = db.scalar(select(func.max(model.Customer.customerNumber)))
        return (next_number or 0) + 1
    except SQLAlchemyError:
        logger.error("Failed query: could not find next customer number", exc_info=True)
        raise


def create_customer(db: Session, customer: schema.CustomerCreate) -> model.Customer:
    logger.info("Create operation started: customer")
    data = customer.model_dump(exclude_none=True)
    if "customerNumber" not in data:
        data["customerNumber"] = _next_customer_number(db)

    db_customer = model.Customer(**data)
    try:
        db.add(db_customer)
        db.commit()
        db.refresh(db_customer)
        logger.info("Create operation completed: customer ID %s", db_customer.customerNumber)
        return db_customer
    except SQLAlchemyError:
        db.rollback()
        logger.error("Create operation failed: customer", exc_info=True)
        raise


def get_customer(db: Session, customer_number: int) -> model.Customer | None:
    logger.info("Read query started: customer ID %s", customer_number)
    try:
        customer = db.scalar(
            select(model.Customer)
            .options(
                selectinload(model.Customer.orders),
                selectinload(model.Customer.payments),
            )
            .where(model.Customer.customerNumber == customer_number)
        )
        if customer is None:
            logger.warning("Customer not found: ID %s", customer_number)
        else:
            logger.info("Read query completed: customer ID %s", customer_number)
        return customer
    except SQLAlchemyError:
        logger.error("Read query failed: customer ID %s", customer_number, exc_info=True)
        raise


def list_customers(db: Session, skip: int = 0, limit: int = 10) -> list[model.Customer]:
    logger.info("Read query started: list customers skip=%s limit=%s", skip, limit)
    try:
        customers = list(
            db.scalars(
                select(model.Customer)
                .options(
                    selectinload(model.Customer.orders),
                    selectinload(model.Customer.payments),
                )
                .order_by(model.Customer.customerNumber)
                .offset(skip)
                .limit(limit)
            ).all()
        )
        logger.info("Read query completed: returned %s customers", len(customers))
        return customers
    except SQLAlchemyError:
        logger.error("Read query failed: list customers", exc_info=True)
        raise


def update_customer(
    db: Session, customer_number: int, customer_update: schema.CustomerUpdate
) -> model.Customer | None:
    logger.info("Update operation started: customer ID %s", customer_number)
    db_customer = get_customer(db, customer_number)
    if db_customer is None:
        logger.warning("Update operation skipped: customer ID %s not found", customer_number)
        return None

    update_data = customer_update.model_dump(exclude_unset=True)
    logger.info(
        "Update operation fields for customer ID %s: %s",
        customer_number,
        sorted(update_data.keys()),
    )
    for field, value in update_data.items():
        setattr(db_customer, field, value)

    try:
        db.commit()
        db.refresh(db_customer)
        logger.info("Update operation completed: customer ID %s", customer_number)
        return db_customer
    except SQLAlchemyError:
        db.rollback()
        logger.error("Update operation failed: customer ID %s", customer_number, exc_info=True)
        raise


def delete_customer(db: Session, customer_number: int) -> bool:
    logger.info("Delete operation started: customer ID %s", customer_number)
    db_customer = get_customer(db, customer_number)
    if db_customer is None:
        logger.warning("Delete operation skipped: customer ID %s not found", customer_number)
        return False

    try:
        db.delete(db_customer)
        db.commit()
        logger.info("Delete operation completed: customer ID %s", customer_number)
        return True
    except SQLAlchemyError:
        db.rollback()
        logger.error("Delete operation failed: customer ID %s", customer_number, exc_info=True)
        raise
