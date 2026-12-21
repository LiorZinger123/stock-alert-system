import asyncio
import logging
from services.outbox_service import OutboxService


logger = logging.getLogger("OutboxWorker")


class OutboxWorker:
    def __init__(self, outbox_service: OutboxService, interval_seconds: float = 1.0):
        self.outbox_service = outbox_service
        self.interval_seconds = interval_seconds

    async def start(self) -> None:
        while True:
            try:
                processed = await self.outbox_service.process_pending()
                if processed:
                    logger.info("Published %s outbox events", processed)
            except Exception:
                logger.exception("Outbox worker iteration failed")
            await asyncio.sleep(self.interval_seconds)
