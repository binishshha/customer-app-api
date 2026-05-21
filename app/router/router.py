import asyncio
import time
from collections.abc import Callable

from fastapi import APIRouter, Depends, HTTPException, Query, Response, status
from sqlalchemy.exc import IntegrityError, SQLAlchemyError
from sqlalchemy.orm import Session

from app.crud import crud
from app.core.logger import get_logger
from app.db.database import SessionLocal, get_db
from app.schemas import schema


logger = get_logger(__name__)
router = APIRouter(prefix="/customers", tags=["customers"])
count_router = APIRouter(tags=["counts"])


def _count_response(table_name: str, count: int) -> dict[str, int]:
    logger.info("Count response success: table=%s total=%s", table_name, count)
    return {table_name: count}


def _run_count_with_new_session(count_func: Callable[[Session], int]) -> int:
    db = SessionLocal()
    try:
        return count_func(db)
    finally:
        db.close()


async def _run_count_concurrently(count_func: Callable[[Session], int]) -> int:
    return await asyncio.to_thread(_run_count_with_new_session, count_func)


@router.post("/", response_model=schema.CustomerOut, status_code=status.HTTP_201_CREATED)
def create_customer(customer: schema.CustomerCreate, db: Session = Depends(get_db)):
    logger.info("POST /customers")
    try:
        return crud.create_customer(db, customer)
    except IntegrityError as exc:
        logger.warning("Customer create failed because of invalid related data")
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Customer could not be created. Check customerNumber and salesRepEmployeeNumber.",
        ) from exc
    except SQLAlchemyError as exc:
        logger.error("POST /customers failed", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Database error while creating customer.",
        ) from exc


@router.get("/", response_model=list[schema.CustomerOut])
def list_customers(
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=10, ge=1, le=100),
    db: Session = Depends(get_db),
):
    logger.info("GET /customers skip=%s limit=%s", skip, limit)
    return crud.list_customers(db, skip=skip, limit=limit)


@router.get("/count")
def get_customers_count(db: Session = Depends(get_db)):
    logger.info("GET /customers/count")
    try:
        return _count_response("customers", crud.get_customers_count(db))
    except SQLAlchemyError as exc:
        logger.error("GET /customers/count failed", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Database error while counting customers.",
        ) from exc


@router.get("/{customerNumber}", response_model=schema.CustomerOut)
def get_customer(customerNumber: int, db: Session = Depends(get_db)):
    logger.info("GET /customers/%s", customerNumber)
    customer = crud.get_customer(db, customerNumber)
    if customer is None:
        logger.warning("404 response for customer ID %s", customerNumber)
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Customer {customerNumber} not found",
        )
    return customer


@router.put("/{customerNumber}", response_model=schema.CustomerOut)
def update_customer(
    customerNumber: int,
    customer_update: schema.CustomerUpdate,
    db: Session = Depends(get_db),
):
    logger.info("PUT /customers/%s", customerNumber)
    try:
        customer = crud.update_customer(db, customerNumber, customer_update)
    except IntegrityError as exc:
        logger.warning("Customer update failed because of invalid related data")
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Customer could not be updated. Check salesRepEmployeeNumber.",
        ) from exc
    except SQLAlchemyError as exc:
        logger.error("PUT /customers/%s failed", customerNumber, exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Database error while updating customer.",
        ) from exc

    if customer is None:
        logger.warning("404 response for customer ID %s", customerNumber)
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Customer {customerNumber} not found",
        )
    return customer


@router.delete("/{customerNumber}", status_code=status.HTTP_204_NO_CONTENT)
def delete_customer(customerNumber: int, db: Session = Depends(get_db)):
    logger.info("DELETE /customers/%s", customerNumber)
    try:
        deleted = crud.delete_customer(db, customerNumber)
    except IntegrityError as exc:
        logger.warning("Customer delete failed because related records exist")
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Customer has related records and cannot be deleted safely.",
        ) from exc
    except SQLAlchemyError as exc:
        logger.error("DELETE /customers/%s failed", customerNumber, exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Database error while deleting customer.",
        ) from exc

    if not deleted:
        logger.warning("404 response for customer ID %s", customerNumber)
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Customer {customerNumber} not found",
        )
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@count_router.get("/orders/count")
def get_orders_count(db: Session = Depends(get_db)):
    logger.info("GET /orders/count")
    try:
        return _count_response("orders", crud.get_orders_count(db))
    except SQLAlchemyError as exc:
        logger.error("GET /orders/count failed", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Database error while counting orders.",
        ) from exc


@count_router.get("/products/count")
def get_products_count(db: Session = Depends(get_db)):
    logger.info("GET /products/count")
    try:
        return _count_response("products", crud.get_products_count(db))
    except SQLAlchemyError as exc:
        logger.error("GET /products/count failed", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Database error while counting products.",
        ) from exc


@count_router.get("/employees/count")
def get_employees_count(db: Session = Depends(get_db)):
    logger.info("GET /employees/count")
    try:
        return _count_response("employees", crud.get_employees_count(db))
    except SQLAlchemyError as exc:
        logger.error("GET /employees/count failed", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Database error while counting employees.",
        ) from exc


@count_router.get("/offices/count")
def get_offices_count(db: Session = Depends(get_db)):
    logger.info("GET /offices/count")
    try:
        return _count_response("offices", crud.get_offices_count(db))
    except SQLAlchemyError as exc:
        logger.error("GET /offices/count failed", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Database error while counting offices.",
        ) from exc


@count_router.get("/payments/count")
def get_payments_count(db: Session = Depends(get_db)):
    logger.info("GET /payments/count")
    try:
        return _count_response("payments", crud.get_payments_count(db))
    except SQLAlchemyError as exc:
        logger.error("GET /payments/count failed", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Database error while counting payments.",
        ) from exc


@count_router.get("/orderdetails/count")
def get_orderdetails_count(db: Session = Depends(get_db)):
    logger.info("GET /orderdetails/count")
    try:
        return _count_response("orderdetails", crud.get_orderdetails_count(db))
    except SQLAlchemyError as exc:
        logger.error("GET /orderdetails/count failed", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Database error while counting order details.",
        ) from exc


@count_router.get("/productlines/count")
def get_productlines_count(db: Session = Depends(get_db)):
    logger.info("GET /productlines/count")
    try:
        return _count_response("productlines", crud.get_productlines_count(db))
    except SQLAlchemyError as exc:
        logger.error("GET /productlines/count failed", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Database error while counting product lines.",
        ) from exc


@count_router.get("/overall_counts")
async def get_overall_counts():
    logger.info("GET /overall_counts")
    start_time = time.perf_counter()
    logger.info("Starting all table count tasks concurrently")

    tasks = (
        _run_count_concurrently(crud.get_customers_count),
        _run_count_concurrently(crud.get_orders_count),
        _run_count_concurrently(crud.get_products_count),
        _run_count_concurrently(crud.get_employees_count),
        _run_count_concurrently(crud.get_offices_count),
        _run_count_concurrently(crud.get_payments_count),
        _run_count_concurrently(crud.get_orderdetails_count),
        _run_count_concurrently(crud.get_productlines_count),
    )

    try:
        (
            customers,
            orders,
            products,
            employees,
            offices,
            payments,
            orderdetails,
            productlines,
        ) = await asyncio.gather(*tasks)
    except SQLAlchemyError as exc:
        logger.error("GET /overall_counts failed", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Database error while loading overall counts.",
        ) from exc

    elapsed_ms = (time.perf_counter() - start_time) * 1000
    logger.info("asyncio.gather completed for overall counts")
    logger.info("GET /overall_counts completed in %.2f ms", elapsed_ms)

    return {
        "customers": customers,
        "orders": orders,
        "products": products,
        "employees": employees,
        "offices": offices,
        "payments": payments,
        "orderdetails": orderdetails,
        "productlines": productlines,
    }
