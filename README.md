# Stock Alert System

Stock Alert System is a full-stack application for tracking stocks and creating stock price alerts.
The frontend uses React, while the backend is built with FastAPI, PostgreSQL, Redis, and RabbitMQ.

![System Architecture](docs/system-architecture.svg)

## Features

- Local and Google authentication.
- Stock search and current price lookup.
- Create, update, and delete price alerts.
- Background stock-price monitoring.
- Price-trigger validation.
- Email and WebSocket notifications.
- Reliable event delivery using the Outbox pattern.

## Components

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

Update [backend/.env](/C:/Users/User/OneDrive/Desktop/Lior/Projects/stock-alert-system/backend/.env) and [frontend/.env](/C:/Users/User/OneDrive/Desktop/Lior/Projects/stock-alert-system/frontend/.env).

Do not change Docker service hostnames such as `db`, `redis`, or `rabbitmq` when running inside Docker.

## Run with Docker

Build and start the complete system:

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

Relevant tables:

- `outbox_events`: Events waiting for publication or currently leased for processing.
- `processed_events`: Idempotency records used by Consumers.

Inspect Outbox state:

```sql
SELECT id, event_type, status, attempts, lease_until, last_error
FROM outbox_events
ORDER BY id DESC;

SELECT event_id, event_type, status, result
FROM processed_events
ORDER BY event_id DESC;
```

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

## Run Locally Without Docker Containers

Backend:

```powershell
cd backend
Copy-Item .env.example .env
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m alembic upgrade head
.\.venv\Scripts\python.exe -m uvicorn main:app --reload
```

Frontend:

```powershell
cd frontend
Copy-Item .env.example .env
npm install
npm run dev
```

PostgreSQL, Redis, and RabbitMQ must still run separately or through Docker.

## Documentation

- [Backend documentation](backend/README.md)
- [Frontend documentation](frontend/README.md)
