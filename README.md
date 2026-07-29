# MarketPulse AI

MarketPulse AI is a real-time market intelligence platform that ingests financial news from RSS feeds, processes it through an AI reasoning engine, and surfaces structured insights about market impact, affected companies, and sector exposure.

It was built to solve a specific problem: financial news is noisy, fragmented, and time-consuming to analyze. MarketPulse AI automates the ingestion-to-insight pipeline so that investors and analysts can focus on decision-making instead of manual research.

The platform is designed for individual investors, research analysts, and anyone who needs to stay on top of macroeconomic events and their downstream effects on companies and sectors.

## Current Status

> **This project is currently under active development.**

Core infrastructure (ingestion, AI reasoning, company intelligence, search, and the frontend dashboard) is functional but not yet production-hardened. Features, APIs, and data models may change as the project evolves. There is no authentication on the frontend yet, and deployment tooling (Docker, CI/CD) has not been set up.

## Features

### Backend

- Async RSS ingestion engine with concurrent feed fetching, normalization, and deduplication
- Event storage with full audit trail (SQLite for development, PostgreSQL for production)
- REST API with public read-only endpoints and authenticated admin routes (JWT)
- Database migrations via Alembic
- Structured logging and health monitoring

### AI Reasoning

- Multi-provider AI pipeline with automatic fallback (Groq, Gemini, Mock)
- Structured reasoning output: market outlook, confidence score, time horizon, priority level, scenario analysis, second-order effects
- Jinja2-based prompt system separating prompt engineering from application code
- Pydantic validation on all AI outputs to reject malformed responses before persistence
- Hallucination detection against deterministically extracted entities

### Intelligence Pipeline

- Automatic entity extraction, topic classification, and sector mapping
- Knowledge graph with relationship modeling between entities
- Company-level intelligence aggregation (directional impact, drivers, overall assessment)
- Company import from exchange data (NSE) with alias generation and linking

### Search

- Full-text search across events with filtering by source, country, and date range
- Company search with fuzzy matching across names, tickers, and aliases

### Frontend

- Next.js dashboard with event feed, event intelligence detail pages, and company intelligence views
- Real-time data fetching via React Query with proper loading and error states
- Market snapshot, AI reasoning breakdown, company impact analysis, and historical analogues
- Responsive dark-mode design with Tailwind CSS and shadcn/ui components

## Architecture

The system follows a layered async architecture:

```
RSS / News Sources
       |
       v
  Ingestion Engine
       |
       v
  Intelligence Pipeline (entity extraction, classification, company mapping)
       |
       v
  AI Reasoning Engine (Groq / Gemini / Mock fallback cascade)
       |
       v
  Persistence Layer (SQLAlchemy 2.0 async)
       |
       v
  API Layer (FastAPI)
       |
       v
  Frontend (Next.js)
```

Services own transactions. Repositories handle persistence. Routers handle HTTP concerns. AI prompts live in Jinja2 templates. AI outputs are validated through Pydantic schemas before being stored as JSONB payloads.

For more detail, see [architecture.md](architecture.md).

## Technology Stack

| Layer | Technologies |
|-------|-------------|
| **Frontend** | Next.js 16, React 19, TypeScript, Tailwind CSS, shadcn/ui, React Query, Zustand, Recharts, Framer Motion |
| **Backend** | Python 3.10+, FastAPI, SQLAlchemy 2.0 (async), Pydantic 2.0, Alembic |
| **Database** | SQLite (development), PostgreSQL (production) |
| **AI** | Groq, Google Gemini, Jinja2 prompt templates |
| **Testing** | Pytest, pytest-asyncio, Ruff, Black, Mypy, ESLint |

## Getting Started

### Prerequisites

- Python 3.10+
- Node.js 18+ with pnpm
- Git

### Backend Setup

```bash
# Clone the repository
git clone https://github.com/SHASHVAT999/MarketPulseAI.git
cd MarketPulseAI

# Create and activate a virtual environment
python -m venv venv
source venv/bin/activate  # Windows: .\venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Configure environment
cp .env.example .env
# Edit .env and add your API keys (GROQ_API_KEY, GEMINI_API_KEY, etc.)

# Initialize the database
alembic upgrade head

# Start the server
uvicorn app.main:app --reload --port 8000
```

The API docs will be available at `http://localhost:8000/docs`.

### Frontend Setup

```bash
cd frontend

# Install dependencies
pnpm install

# Start the development server
pnpm dev
```

The frontend will be available at `http://localhost:3000`.

### Environment Variables

Copy `.env.example` to `.env` in the backend root. Key variables:

- `GROQ_API_KEY` / `GEMINI_API_KEY` - AI provider credentials
- `DATABASE_TYPE` - `sqlite` (default) or `postgres`
- `JWT_SECRET_KEY` - Change this before any deployment
- `INITIAL_ADMIN_USER` / `INITIAL_ADMIN_PASSWORD` - Admin credentials (change defaults)

See `.env.example` for the full list with descriptions.

## API Reference

See [API_REFERENCE.md](API_REFERENCE.md) for the complete endpoint documentation.

## Roadmap

Upcoming work, roughly in priority order:

- [ ] Frontend authentication and user accounts
- [ ] Watchlists and portfolio tracking
- [ ] Push notifications (Telegram, email)
- [ ] Real-time WebSocket updates
- [ ] Portfolio-level intelligence aggregation
- [ ] Docker and docker-compose for deployment
- [ ] CI/CD pipeline (GitHub Actions)
- [ ] Production deployment guide

## Contributing

Contributions are welcome. Before submitting a pull request, please make sure:

1. All tests pass: `pytest`
2. Code is formatted: `black .`
3. Linting passes: `ruff check .`
4. Type checks pass: `mypy .`
5. Frontend builds: `pnpm build`

## License

This project is licensed under the MIT License. See the LICENSE file for details.
