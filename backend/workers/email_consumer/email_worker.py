import json
import logging
import asyncio
import aio_pika
from helpers.enums import AlertStatus
from .email_service import EmailService
from .email_settings import email_settings
from core.database import AsyncSessionLocal
from helpers.constants import EMAIL_NOTIFICATION_QUEUE_NAME
from ..shared.worker_alert_service import WorkerAlertService
from services.notification_service import NotificationService


logger = logging.getLogger("EmailWorker")


class EmailWorker:
    def __init__(
        self,
        amqp_url: str,
        notification_service: NotificationService
    ):
        self.amqp_url = amqp_url
        self.email_service = EmailService()
        self.alert_service = WorkerAlertService(AsyncSessionLocal)
        self.notification_service = notification_service
        self.queue_name = EMAIL_NOTIFICATION_QUEUE_NAME

    async def start(self) -> None:
        connection = await aio_pika.connect_robust(self.amqp_url)
        async with connection:
            channel = await connection.channel()
            await channel.set_qos(prefetch_count=1)
            
            queue = await channel.declare_queue(self.queue_name, durable=True)
            logger.info(f"EmailWorker listening to queue: {self.queue_name}")
            
            async with queue.iterator() as queue_iter:
                async for message in queue_iter:
                    async with message.process():
                        try:
                            body = json.loads(message.body.decode())
                            event_id = body.get("event_id")
                            event_type = body.get("event_type", "email.alert_triggered")
                            payload = body.get("payload", body)
                            alert_id = payload.get('alert_id')
                            logger.info(f"Received message for alert: {alert_id}")

                            if event_id is None:
                                raise ValueError("Email event is missing event_id")

                            should_process = await self.alert_service.try_start_event(
                                int(event_id),
                                event_type
                            )
                            if should_process:
                                await self.send_email_task(
                                    event_id=int(event_id),
                                    **payload
                                )
                            elif await self.alert_service.is_event_finished(int(event_id)):
                                logger.info("Event %s was already processed; acknowledging", event_id)
                            else:
                                logger.warning("Event %s is still processing; requeueing", event_id)
                                await message.nack(requeue=True)
                        except Exception as e:
                            logger.exception(f"Error processing email message: {e}")
                            await asyncio.sleep(2)
                            raise e

    async def send_email_task(
        self, 
        event_id: int,
        user_id: int, 
        alert_id: int, 
        user_email: str, 
        symbol: str, 
        target_price: str, 
        current_price: str, 
        condition: str
    ) -> bool:
        logger.info(f"Processing email for alert {alert_id}")

        existing_status = await self.alert_service.get_alert_status(alert_id)
        if existing_status == AlertStatus.SENT.value:
            await self.alert_service.finish_event(event_id)
            logger.info("Alert %s is already SENT; skipping duplicate email", alert_id)
            return True
        
        last_error: Exception | None = None
        max_attempts = max(1, email_settings.SMTP_MAX_ATTEMPTS)
        email_sent = False

        for attempt in range(1, max_attempts + 1):
            try:
                await self.email_service.send(
                    email=user_email,
                    alert_id=alert_id,
                    price=float(current_price),
                    condition=condition,
                    ticker=symbol,
                    target_price=target_price
                )
                email_sent = True
                break
            except Exception as exc:
                last_error = exc
                if attempt < max_attempts:
                    delay = email_settings.SMTP_RETRY_DELAY_SECONDS * (2 ** (attempt - 1))
                    await asyncio.sleep(delay)

        if email_sent:
            await self.alert_service.update_alert_status(
                alert_id,
                AlertStatus.SENT,
                [{
                    "event_type": "alert.status_changed",
                    "destination_queue": self.notification_service.alert_status_queue_name,
                    "payload": self.notification_service.build_alert_status_payload(
                        user_id,
                        alert_id,
                        AlertStatus.SENT
                    )
                }]
            )
            await self.alert_service.finish_event(event_id)
            logger.info("Email sent and status updated for %s", alert_id)
            return True

        await self.alert_service.update_alert_status(
            alert_id,
            AlertStatus.FAILED,
            [{
                "event_type": "alert.status_changed",
                "destination_queue": self.notification_service.alert_status_queue_name,
                "payload": self.notification_service.build_alert_status_payload(
                    user_id,
                    alert_id,
                    AlertStatus.FAILED
                )
            }]
        )
        await self.alert_service.finish_event(
            event_id,
            result=f"failed: {str(last_error)}"
        )
        if last_error is not None:
            raise last_error
        raise RuntimeError("Email send failed without an error")
