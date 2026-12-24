from fastapi import FastAPI, Depends

from sqlalchemy.orm import Session

from app.database import (
    Base,
    engine,
    get_db
)

from app.queries.sales import (
    get_total_sales,
    get_total_orders,
    get_top_products
)

from app.models.report import (
    OrderSummaryRead,
    OrderItemRead,
    ProcessedEvent
)

app = FastAPI(
    title="CQRS Reporting Service"
)


@app.on_event("startup")
def startup():

    Base.metadata.create_all(bind=engine)


@app.get("/reports/dashboard")
def dashboard(
    db: Session = Depends(get_db)
):

    return {
        "total_sales": str(
            get_total_sales(db)
        ),
        "total_orders": get_total_orders(db),
        "top_products": get_top_products(db)
    }


@app.get("/reports/orders/{user_id}")
def customer_orders(
    user_id: str,
    db: Session = Depends(get_db)
):

    orders = db.query(
        OrderSummaryRead
    ).filter(
        OrderSummaryRead.user_id == user_id
    ).order_by(
        OrderSummaryRead.created_at.desc()
    ).all()

    return orders


@app.get("/health")
def health():

    return {
        "service": "reporting-service",
        "status": "running"
    }