# MarketPulse AI - Architecture

## System Overview
The MarketPulse AI is an async Python 3.11+ application that ingests macroeconomic events via RSS, normalizes them, and enriches them using AI providers (Gemini/Groq) to determine market implications.

## Layered Architecture

1. **API Layer (`app/api/`)**
   - FastAPI routers grouped by bounded context (e.g. `auth.py`, `sources.py`, `metrics.py`).
   - Responsible for HTTP request/response handling and authentication.
   - *Constraint:* Cannot interact directly with models or repositories.

2. **Service Layer (`app/services/`)**
   - Contains all business logic (`IngestionService`, `MetricsService`, `DeliveryService`).
   - **Transaction Ownership:** The Service layer is strictly responsible for managing `AsyncSession` transactions (begin, commit, rollback). Repositories must *never* commit or rollback sessions.

3. **Repository Layer (`app/repositories/`)**
   - Encapsulates meaningful persistence logic, aggregate loading, complex queries, and duplication resolution.
   - Examples: `EventRepository` (bulk upserts), `MetricsRepository` (complex analytical queries).
   - *Constraint:* Thin wrappers around SQLAlchemy CRUD (like `NotificationRepository`) are omitted in favor of direct service manipulation. Repositories *require* a session to be injected and operate within the service's transaction boundary.

4. **Data Model Layer (`app/models/`)**
   - SQLAlchemy 2.0 declarative models.

## AI Subsystem
- **Provider Cascade:** Orchestrator attempts Groq -> Gemini -> Mock based on availability.
- **Prompts Registry:** Managed via Jinja2 templates located in `app/services/ai/prompts/` to separate code from narrative instructions.

## Delivery Subsystem
- **Dispatcher Pattern:** Separated into `service.py` (workflow evaluation), `dispatcher.py` (queue processing), `formatter.py` (message construction), and `providers/` (e.g., Telegram).
