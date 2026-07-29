# MarketPulse AI - Architecture

## System Overview

MarketPulse AI is an async Python 3.11+ application that ingests macroeconomic events via RSS feeds, normalizes them, and enriches them using AI providers (Groq/Gemini) to determine market implications. A Next.js frontend provides the user-facing intelligence experience.

## Data Flow

```
RSS / News Sources
       |
       v
  Ingestion Engine (async feed fetching, normalization, deduplication)
       |
       v
  Intelligence Pipeline (entity extraction, topic classification, company mapping)
       |
       v
  AI Reasoning Engine (Groq -> Gemini -> Mock cascade)
       |
       v
  Persistence Layer (SQLAlchemy 2.0 async, SQLite/PostgreSQL)
       |
       v
  API Layer (FastAPI, public + admin routes)
       |
       v
  Frontend (Next.js, React Query)
```

## Layered Architecture

### 1. API Layer (`app/api/`)
- FastAPI routers grouped by bounded context (`auth.py`, `sources.py`, `metrics.py`, `intelligence.py`, `search.py`).
- Public frontend endpoints are separated from authenticated admin routes.
- Routers handle HTTP concerns only. They do not interact directly with models or repositories.

### 2. Service Layer (`app/services/`)
- Contains all business logic: `IngestionService`, `MetricsService`, `DeliveryService`, `CompanyIntelligenceService`, `SearchService`, etc.
- **Transaction ownership**: Services manage `AsyncSession` transactions (begin, commit, rollback). Repositories never commit or rollback sessions.

### 3. Repository Layer (`app/repositories/`)
- Encapsulates persistence logic, aggregate loading, and complex queries.
- Repositories require an injected session and operate within the service's transaction boundary.

### 4. Data Model Layer (`app/models/`)
- SQLAlchemy 2.0 declarative models with Alembic migrations.

## AI Reasoning Engine

The reasoning engine transforms raw event data into structured market intelligence.

**Provider cascade**: Orchestrator attempts Groq, then Gemini, then Mock based on availability and error handling.

**Prompt system**: Jinja2 templates in `app/services/ai/prompts/` separate prompt engineering from code.

**Validation**: Pydantic schemas (`ReasoningOutputSchema`) enforce strict typing on AI outputs. Malformed responses are rejected before persistence. The orchestrator retries or falls through to the next provider.

**Output fields**: `market_outlook`, `time_horizon`, `confidence`, `priority`, `biggest_takeaway`, `things_to_watch`, `affected_sectors`, `positive_companies`, `negative_companies`, `neutral_companies`, scenario analysis, and second-order effects.

**Persistence**: The full `ReasoningOutputSchema` is serialized into a JSONB `payload` column on `reasoning_outputs`, requiring no schema migrations when new AI fields are added.

## Company Intelligence

The Company Intelligence domain provides per-company aggregated market intelligence by combining event linkage data with AI reasoning outputs.

**Resolution**: Case-insensitive lookup across company name, ticker, and aliases.

**Aggregation**: For each linked event, the service extracts directional impact (positive/negative/neutral), drivers, affected sectors, and things to watch. It computes an overall assessment (Bullish/Bearish/Mixed/Neutral) and a weighted confidence score.

**Key components**:
- `CompanyIntelligenceService` (`app/services/company_intelligence/`)
- `CompanyRepository` (`app/repositories/company_repository.py`)
- Domain schemas in `app/schemas/company_intelligence.py`

## Delivery Subsystem

**Dispatcher pattern**: Separated into `service.py` (workflow evaluation), `dispatcher.py` (queue processing), `formatter.py` (message construction), and `providers/` (e.g., Telegram).

## Frontend Architecture

The frontend is a Next.js application using the App Router with a `(dashboard)` route group. Key patterns:

- **Data fetching**: React Query hooks (`useEventIntelligence`, `useCompanyIntelligence`, `useSearch`, `useHomeData`) with Axios API client.
- **State management**: Zustand for auth state, React Query for server state.
- **Component structure**: Modular components organized by feature (`components/events/`, `components/company/`, `components/home/`).
- **Styling**: Tailwind CSS with shadcn/ui components.
