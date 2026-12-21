# Backend

The backend uses FastAPI and provides the REST API, WebSocket gateway, and background-worker infrastructure.

## Components

- `main.py`: Application creation, routers, CORS, lifespan, and WebSocket consumers.
- `api/routes`: REST and WebSocket endpoints.
- `api/schemas`: Pydantic request and response schemas.
- `db/models.py`: SQLAlchemy models.
- `services`: Authentication, Assets, Alerts, Cache, Notifications, and Outbox.
- `workers`: Price Monitor, Trigger Checker, Price Broadcast, Email, DB Sync, and Outbox.
- `migrations`: Alembic migrations.

## Technology Stack

- FastAPI and Uvicorn
- SQLAlchemy Async and asyncpg
- PostgreSQL
- Redis
- RabbitMQ and aio-pika
- Alembic
- aiosmtplib
- yfinance

## API Routes

- `GET /health`: Health check.
- `/auth`: Register, login, logout, refresh, and Google login.
- `/me`: Current-user verification.
- `/alerts`: List, create, update, and delete alerts.
- `/assets`: Search stocks, retrieve asset details, and retrieve prices.
- `/ws/{user_id}`: Real-time updates.

Full Swagger documentation is available at `http://localhost:8000/docs`.

## Run the Backend

Using Docker:

```powershell
docker compose up -d --build backend
docker compose exec backend alembic upgrade head
```

Run locally:

```powershell
cd backend
Copy-Item .env.example .env
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m alembic upgrade head
.\.venv\Scripts\python.exe -m uvicorn main:app --reload --host 0.0.0.0 --port 8000
```

## Workers

The workers run in separate Docker containers:

```text
python -m workers.price_monitor.main
python -m workers.trigger_checker.main
python -m workers.price_broadcast.main
python -m workers.email_consumer.main
python -m workers.db_sync.main
python -m workers.outbox.main
```

## Alert and Outbox Flow

1. `trigger_checker` detects an alert that matches a market price.
2. It changes the alert to `PENDING`.
3. It creates Outbox events in the same database transaction.
4. `outbox_worker` publishes the events to RabbitMQ.
5. `email_consumer` sends the email and changes the alert to `SENT` or `FAILED`.
6. Status changes are also emitted through Outbox events.

Each RabbitMQ message contains:

- `event_id`
- `event_type`
- `payload`

The Consumer uses `processed_events` and leases for idempotency and recovery.

## Database

Database configuration is in [core/config.py](core/config.py).
The asynchronous SQLAlchemy setup is in [core/database.py](core/database.py).

Create a migration:

```powershell
docker compose exec backend alembic revision --autogenerate -m "describe_change"
docker compose exec backend alembic upgrade head
```

Connect to PostgreSQL directly:

```powershell
docker compose exec db psql -U postgres
```

## SMTP

Configure the following values in `backend/.env`:

```text
SMTP_SERVER=smtp.gmail.com
SMTP_PORT=587
SMTP_USER=your-email@example.com
SMTP_PASSWORD=your-app-password
```

## Local Validation

Compile Python sources:

```powershell
.\.venv\Scripts\python.exe -m compileall -q db services workers migrations
```

Check the Alembic migration head:

```powershell
.\.venv\Scripts\python.exe -m alembic heads
```
