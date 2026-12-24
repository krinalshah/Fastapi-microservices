from sqlalchemy import func, desc

from app.models.report import (
    OrderSummaryRead,
    OrderItemRead
)


def get_total_sales(db):

    result = db.query(
        func.sum(
            OrderSummaryRead.total_amount
        )
    ).filter(
        OrderSummaryRead.order_status == "completed"
    ).scalar()

    return result or 0


def get_total_orders(db):

    return db.query(
        func.count(OrderSummaryRead.order_id)
    ).scalar()


def get_top_products(db):

    result = (
        db.query(
            OrderItemRead.product_id,
            OrderItemRead.product_name,
            func.sum(
                OrderItemRead.quantity
            ).label("total_quantity"),
            func.sum(
                OrderItemRead.quantity *
                OrderItemRead.price
            ).label("revenue")
        )
        .join(
            OrderSummaryRead,
            OrderItemRead.order_id ==
            OrderSummaryRead.order_id
        )
        .filter(
            OrderSummaryRead.order_status == "completed"
        )
        .group_by(
            OrderItemRead.product_id,
            OrderItemRead.product_name
        )
        .order_by(
            desc("total_quantity")
        )
        .limit(10)
        .all()
    )

    return [
        {
            "product_id": row.product_id,
            "product_name": row.product_name,
            "total_quantity": row.total_quantity,
            "revenue": str(row.revenue)
        }
        for row in result
    ]