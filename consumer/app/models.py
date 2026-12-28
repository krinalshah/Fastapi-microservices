from sqlalchemy import (
    Column,
    Integer,
    String,
    DateTime,
    Numeric,
    ForeignKey,
)

from sqlalchemy.dialects.postgresql import UUID

from sqlalchemy.sql import func

from app.database import Base


class OrderSummaryRead(Base):

    __tablename__ = "order_summary_read"

    order_id = Column(
        Integer,
        primary_key=True
    )

    user_id = Column(
        UUID(as_uuid=True),
        nullable=False,
        index=True
    )

    customer_name = Column(
        String(100),
        nullable=False
    )

    total_amount = Column(
        Numeric(10, 2),
        nullable=False
    )

    order_status = Column(
        String(30),
        nullable=False
    )

    created_at = Column(
        DateTime(timezone=True),
        nullable=False,
        index=True
    )


class OrderItemRead(Base):

    __tablename__ = "order_item_read"

    id = Column(
        Integer,
        primary_key=True
    )

    order_id = Column(
        Integer,
        ForeignKey("order_summary_read.order_id"),
        nullable=False,
        index=True
    )

    product_id = Column(
        Integer,
        nullable=False
    )

    product_name = Column(
        String(150),
        nullable=False
    )

    price = Column(
        Numeric(10, 2),
        nullable=False
    )

    quantity = Column(
        Integer,
        nullable=False
    )


class ProcessedEvent(Base):

    __tablename__ = "processed_events"

    # OutboxEvent id. (to verify this data already inserted in read db)
    event_id = Column(
        UUID(as_uuid=True),
        primary_key=True
    )

    processed_at = Column(
        DateTime(timezone=True),
        server_default=func.now()
    )