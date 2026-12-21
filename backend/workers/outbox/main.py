import asyncio
import logging
from core.database import AsyncSessionLocal
from services.container import rabbitmq_publisher
from services.outbox_service import OutboxService
from .outbox_worker import OutboxWorker


logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("OutboxWorkerMain")


async def main() -> None:
    outbox_service = OutboxService(AsyncSessionLocal, rabbitmq_publisher)
    worker = OutboxWorker(outbox_service)
    logger.info("Outbox worker started")
    try:
        await worker.start()
    finally:
        await rabbitmq_publisher.close()


if __name__ == "__main__":
    asyncio.run(main())
