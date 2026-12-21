import logging
from datetime import datetime, timedelta, timezone
from sqlalchemy import select
from sqlalchemy.ext.asyncio import async_sessionmaker, AsyncSession
from db.models import OutboxEvent
from services.rabbitmq_publisher import RabbitMQPublisher


logger = logging.getLogger(__name__)


class OutboxService:
    def __init__(
        self,
        session_factory: async_sessionmaker[AsyncSession],
        publisher: RabbitMQPublisher
    ):
        self.session_factory = session_factory
        self.publisher = publisher

    async def process_pending(self, limit: int = 100) -> int:
        now = datetime.now(timezone.utc)
        lease_until = now + timedelta(minutes=5)
        async with self.session_factory() as session:
            query = (
                select(OutboxEvent)
                .where(
                    OutboxEvent.available_at <= now,
                    (
                        (OutboxEvent.status == "pending")
                        | (
                            (OutboxEvent.status == "processing")
                            & (
                                (OutboxEvent.lease_until.is_(None))
                                | (OutboxEvent.lease_until <= now)
                            )
                        )
                    )
                )
                .order_by(OutboxEvent.id)
                .limit(limit)
                .with_for_update(skip_locked=True)
            )
            result = await session.execute(query)
            events = list(result.scalars().all())

            for event in events:
                event.status = "processing"
                event.attempts += 1
                event.lease_until = lease_until
            await session.commit()

        processed = 0
        for event in events:
            try:
                await self.publisher.publish_to_queue(
                    event.destination_queue,
                    {
                        "event_id": event.id,
                        "event_type": event.event_type,
                        "payload": event.payload
                    }
                )
                async with self.session_factory() as session:
                    stored_event = await session.get(OutboxEvent, event.id)
                    if stored_event:
                        stored_event.status = "published"
                        stored_event.processed_at = datetime.now(timezone.utc)
                        stored_event.last_error = None
                        stored_event.lease_until = None
                        await session.commit()
                    processed += 1
            except Exception as exc:
                async with self.session_factory() as session:
                    stored_event = await session.get(OutboxEvent, event.id)
                    if stored_event:
                        delay_minutes = min(2 ** max(stored_event.attempts - 1, 0), 60)
                        stored_event.status = "pending"
                        stored_event.last_error = str(exc)
                        stored_event.available_at = datetime.now(timezone.utc) + timedelta(minutes=delay_minutes)
                        await session.commit()
                logger.exception("Failed to publish outbox event %s", event.id)

        return processed
