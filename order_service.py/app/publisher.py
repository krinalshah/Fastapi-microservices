import json
import time

from sqlalchemy.orm import Session

from app.database import get_db
from app.models.outbox import OutboxEvent
from app.redis_client import redis_client, STREAM_NAME


def publish_outbox_events():

    db: Session = get_db()

    try:

        events = (
            db.query(OutboxEvent)
            .filter(OutboxEvent.published == False)
            .order_by(OutboxEvent.created_at.asc())
            .limit(100)
            .all()
        )

        for event in events:

            try:

                redis_client.xadd(
                    STREAM_NAME,
                    {
                        "event_id": str(event.id),
                        "event_type": event.event_type,
                        "payload": json.dumps(event.payload)
                    }
                )

                event.published = True

                db.commit()

                print(
                    f"Published event: {event.id}"
                )

            except Exception as exc:

                db.rollback()

                print(
                    f"Publishing failed: {exc}"
                )

                break

    finally:

        db.close()


if __name__ == "__main__":

    while True:

        try:
            publish_outbox_events()

        except Exception as exc:
            print(f"Worker error: {exc}")

        time.sleep(2)