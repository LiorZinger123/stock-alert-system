import asyncio
import logging
from core.config import settings
from .outbox_worker import OutboxWorker
from core.database import AsyncSessionLocal
from services.container import rabbitmq_publisher
from services.outbox_service import OutboxService


logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("OutboxWorkerMain")


async def main() -> None:
    outbox_service = OutboxService(AsyncSessionLocal, rabbitmq_publisher)
    worker = OutboxWorker(
        outbox_service,
        interval_seconds=settings.OUTBOX_POLL_INTERVAL_SECONDS
    )
    logger.info("Outbox worker started")
    try:
        await worker.start()
    finally:
        await rabbitmq_publisher.close()


if __name__ == "__main__":
    asyncio.run(main())
