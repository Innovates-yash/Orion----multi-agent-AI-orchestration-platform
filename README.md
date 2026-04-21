# AgentFlow

A multi-agent AI orchestration platform where autonomous AI agents collaborate to complete complex user goals.

## Overview

AgentFlow allows users to submit goals in plain English. The Planner agent breaks goals into subtasks, specialist agents execute them in parallel, and results are streamed live to the dashboard.

## Tech Stack

- **Backend**: Python 3.11, FastAPI, LangGraph, CrewAI
- **Frontend**: Next.js 14, TypeScript, TailwindCSS
- **Database**: PostgreSQL 15 with pgvector extension
- **Cache**: Redis 7
- **Event Bus**: Apache Kafka
- **File Store**: MinIO
- **Observability**: LangSmith, OpenTelemetry, Grafana
- **Package Manager**: Poetry
- **Containerization**: Docker, Docker Compose

## Prerequisites

- Docker and Docker Compose
- Python 3.11+
- Poetry
- Node.js 20+

## Quick Start

1. Clone the repository:
```bash
git clone <repository-url>
cd agentflow
```

2. Copy environment variables:
```bash
cp .env.example .env
```

3. Edit `.env` and set your secret key and API keys

4. Start all services:
```bash
docker compose up
```

5. Access the application:
- **Frontend Dashboard**: http://localhost:3000
- **API Documentation**: http://localhost:8000/docs
- **API**: http://localhost:8000
- **Grafana**: http://localhost:3001 (admin/admin)
- **Prometheus**: http://localhost:9090

## Development

### Backend

```bash
cd backend
poetry install
poetry run alembic upgrade head
poetry run uvicorn app.main:app --reload
```

### Running Tests

```bash
cd backend
poetry run pytest
poetry run pytest --cov=app --cov-report=term
```

## Project Status

**All Phases Complete!** ✅

- ✅ **Phase 1**: FastAPI Foundation + Auth + PostgreSQL + Redis + Docker Compose
- ✅ **Phase 2**: Agent Models + Orchestrator + Planner Agent
- ✅ **Phase 3**: Specialist Agents (Research + Code + Data)
- ✅ **Phase 4**: Memory System (Redis + pgvector)
- ✅ **Phase 5**: WebSocket Streaming + Kafka + Human-in-Loop
- ✅ **Phase 6**: Observability (LangSmith + OpenTelemetry + Cost Tracking)
- ✅ **Phase 7**: Frontend Dashboard (Next.js 14 + Real-time Updates)

## Environment Variables

See `.env.example` for all required environment variables.

Key variables:
- `SECRET_KEY`: JWT secret key (min 32 characters)
- `DATABASE_URL`: PostgreSQL connection string
- `REDIS_URL`: Redis connection string
- `OPENAI_API_KEY`: OpenAI API key for LLM
- `ALLOWED_ORIGINS`: CORS allowed origins

## API Endpoints

### Health
- `GET /health` - Health check with DB and Redis status

### Authentication
- `POST /api/v1/auth/register` - Register new user
- `POST /api/v1/auth/login` - Login and get tokens
- `POST /api/v1/auth/refresh` - Refresh access token
- `POST /api/v1/auth/logout` - Logout
- `GET /api/v1/auth/me` - Get current user

### Users
- `GET /api/v1/users/me` - Get current user info
- `PATCH /api/v1/users/me` - Update current user

## License

MIT

## Contributing

Contributions welcome! Please read contributing guidelines before submitting PRs.
