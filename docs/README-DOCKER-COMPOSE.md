# Docker Compose README

This guide describes how to run the complete Stock Alert System with Docker Compose.

## Prerequisites

- Docker Desktop with Docker Compose.
- An SMTP account for email notifications.
- A Google OAuth Client ID when using Google login.

## Environment Configuration

Copy the example environment files:

```powershell
Copy-Item backend\.env.example backend\.env
Copy-Item frontend\.env.example frontend\.env
```

Update `backend/.env` and `frontend/.env`.
Do not change Docker service hostnames such as `db`, `redis`, or `rabbitmq`.

## Start the System

Build and start all services:

```powershell
docker compose up -d --build
docker compose exec backend alembic upgrade head
docker compose ps
```

Start the system normally after the first build:

```powershell
docker compose up -d
```

Application URLs:

- Frontend: http://localhost:3000
- Backend: http://localhost:8000
- FastAPI documentation: http://localhost:8000/docs
- RabbitMQ management: http://localhost:15672

## Services

| Service | Purpose |
| --- | --- |
| `frontend` | React/Vite user interface |
| `backend` | FastAPI REST API and WebSocket gateway |
| `db` | PostgreSQL database |
| `redis` | Cache, tokens, and temporary data |
| `rabbitmq` | Message broker for asynchronous tasks |
| `price_monitor` | Retrieves stock prices and updates Redis/PostgreSQL |
| `trigger_checker` | Checks active alerts against current prices |
| `outbox_worker` | Publishes Outbox events to RabbitMQ |
| `email_consumer` | Sends emails and updates alert status |
| `price_broadcast` | Sends live price updates to clients |
| `db_sync` | Synchronizes background database data |

## Database Migrations

Create a migration:

```powershell
docker compose exec backend alembic revision --autogenerate -m "describe_change"
```

Apply migrations:

```powershell
docker compose exec backend alembic upgrade head
```

Check the current migration:

```powershell
docker compose exec backend alembic current
```

## Logs

All service logs:

```powershell
docker compose logs -f
```

Alert and Outbox logs:

```powershell
docker compose logs -f backend trigger_checker outbox_worker email_consumer
```

## Outbox Flow

1. `trigger_checker` detects an alert that matches the current price.
2. The alert is changed to `PENDING`.
3. Email and status events are inserted into the Outbox table in the same database transaction.
4. `outbox_worker` publishes pending events to RabbitMQ.
5. `email_consumer` sends the email and changes the alert to `SENT` or `FAILED`.
6. Status events are also processed through the Outbox.

## Stop the System

Stop containers and preserve data:

```powershell
docker compose down
```

Remove containers and volumes:

```powershell
docker compose down -v
```

`docker compose down -v` deletes PostgreSQL and RabbitMQ data.

## Related Documentation

- [AWS Local README](README-AWS-LOCAL.md)
- [Backend README](../backend/README.md)
- [Frontend README](../frontend/README.md)
- [Project README](../README.md)
