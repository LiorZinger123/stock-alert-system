# Stock Alert System

Stock Alert System is a full-stack application for tracking stocks, creating stock price alerts,
and sending notifications by email and WebSocket.

The system is built with React, FastAPI, PostgreSQL, Redis, and RabbitMQ.
It can be run with Docker Compose or in a local AWS-style environment using Floci and Terraform.

![System Architecture](docs/system-architecture.svg)

## Documentation

- [Docker Compose README](docs/README-DOCKER-COMPOSE.md)
- [AWS Local README](docs/README-AWS-LOCAL.md)
- [Backend README](backend/README.md)
- [Frontend README](frontend/README.md)

## Main Features

- Local and Google authentication.
- Stock search and current price lookup.
- Create, update, and delete price alerts.
- Background price monitoring and trigger checking.
- Email and WebSocket notifications.
- Reliable asynchronous event delivery using the Outbox pattern.
