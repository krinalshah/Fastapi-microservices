import json
import uuid

from datetime import datetime, timezone
from decimal import Decimal

from redis.exceptions import ResponseError
from sqlalchemy.exc import IntegrityError

from app.database import SessionLocal

from app.models.report import (
    OrderSummaryRead,
    OrderItemRead,
    ProcessedEvent
)

from app.redis_client import (
    redis_client,
    STREAM_NAME,
    GROUP_NAME,
    CONSUMER_NAME
)


def create_consumer_group():

    try:

        redis_client.xgroup_create(
            STREAM_NAME,
            GROUP_NAME,
            id="0",
            mkstream=True
        )

        print("Consumer group created")

    except ResponseError as exc:

        if "BUSYGROUP" not in str(exc):
            raise


def process_order_created(event):

    db = SessionLocal()

    try:

        event_id = uuid.UUID(event["event_id"])

        # Check whether event was processed already

        existing = db.query(ProcessedEvent).filter(
            ProcessedEvent.event_id == event_id
        ).first()

        if existing:
            return

        created_at = event.get("created_at")

        if created_at:
            created_at = datetime.fromisoformat(
                created_at
            )
        else:
            created_at = datetime.now(timezone.utc)

        order = OrderSummaryRead(
            order_id=event["order_id"],
            user_id=uuid.UUID(event["user_id"]),
            customer_name=event["customer_name"],
            total_amount=Decimal(
                event["total_amount"]
            ),
            order_status=event["order_status"],
            created_at=created_at
        )

        db.add(order)

        for item in event["items"]:

            db.add(
                OrderItemRead(
                    order_id=event["order_id"],
                    product_id=item["product_id"],
                    product_name=item["product_name"],
                    price=Decimal(item["price"]),
                    quantity=item["quantity"]
                )
            )

        db.add(
            ProcessedEvent(
                event_id=event_id
            )
        )

        # All read model changes commit together

        db.commit()

        print(
            f"Order {event['order_id']} projected successfully"
        )

    except IntegrityError:

        db.rollback()

        # Unique event ID prevents duplicate projection.
        # Verify the event is recorded before acknowledging.
        processed = db.query(ProcessedEvent).filter(
            ProcessedEvent.event_id == uuid.UUID(
                event["event_id"]
            )
        ).first()

        if not processed:
            raise

    except Exception:

        db.rollback()
        raise

    finally:

        db.close()


def consume_events():

    create_consumer_group()

    print("Listening for order events...")

    while True:

        messages = redis_client.xreadgroup(
            groupname=GROUP_NAME,
            consumername=CONSUMER_NAME,
            streams={
                STREAM_NAME: ">"
            },
            count=10,
            block=5000
        )

        if not messages:
            continue

        for stream, events in messages:

            for message_id, fields in events:

                try:

                    event = json.loads(
                        fields["payload"]
                    )

                    if fields["event_type"] == "OrderCreated":

                        process_order_created(event)

                    else:
                        print(
                            f"Unsupported event: "
                            f"{fields['event_type']}"
                        )
                        continue

                    # Acknowledge only after successful DB commit

                    redis_client.xack(
                        STREAM_NAME,
                        GROUP_NAME,
                        message_id
                    )

                    print(
                        f"Processed message: {message_id}"
                    )

                except Exception as exc:

                    print(
                        f"Consumer error: {exc}"
                    )


if __name__ == "__main__":

    consume_events()