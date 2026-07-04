# MarketPulse AI

**MarketPulse AI** is a production-grade async Python application that ingests real-time macroeconomic events and news, normalizes the data, and enriches it using large language models (Groq/Gemini). It delivers near real-time market implications and signals via a multi-channel notification engine.

## Overview

MarketPulse AI continuously monitors configured RSS feeds to capture breaking financial news and economic indicators. Using a highly concurrent, layered architecture, it extracts structured entities, evaluates market impact, maps relationships, and distributes actionable insights to investors and systems via Telegram or webhooks.

## Key Features

- **Asynchronous Ingestion Engine:** High-performance, concurrent feed fetching and normalization.
- **AI-Powered Reasoning:** Built-in integration with Groq and Gemini to analyze events for bullish/bearish market signals, sentiment, and sector impacts.
- **Knowledge Graph & Entity Extraction:** Automatically extracts companies, ticker symbols, geopolitical entities, and builds relationship mappings.
- **Robust Delivery System:** Policy-based routing, templated formatting, and reliable multi-channel delivery with automatic retries.
- **Advanced Metrics & Telemetry:** Built-in historical validation, success rate tracking, latency distribution, and failure analysis.
- **Production-Ready Administration:** Admin API with JWT authentication, audit logging, system health scoring, and dynamic configuration.

## Technology Stack

- **Language:** Python 3.11+
- **Framework:** FastAPI
- **Database:** SQLAlchemy 2.0 (Async), SQLite / PostgreSQL
- **Migrations:** Alembic
- **Validation:** Pydantic 2.0
- **Testing:** Pytest, pytest-asyncio
- **AI Integrations:** Groq, Google Gemini

## Current Status

**Release v0.3.0 - Production Candidate**
The system has completed core architecture restructuring, rigorous behavioral verification, and technical debt elimination. Full functional test coverage is currently passing and the system is ready for initial deployment.

## Installation & Environment Setup

1. **Clone the repository:**
   ```bash
   git clone https://github.com/SHASHVAT999/MarketPulseAI.git
   cd MarketPulseAI
   ```

2. **Set up the virtual environment:**
   ```bash
   python -m venv venv
   source venv/bin/activate  # On Windows: .\venv\Scripts\activate
   ```

3. **Install dependencies:**
   ```bash
   pip install -r requirements.txt
   ```

4. **Configure the environment:**
   Copy `.env.example` to `.env` and fill in the required API keys (e.g., `GROQ_API_KEY`, `GEMINI_API_KEY`, `TELEGRAM_BOT_TOKEN`, `JWT_SECRET_KEY`).

5. **Initialize the database:**
   ```bash
   alembic upgrade head
   ```

## Running Locally

To start the FastAPI server:
```bash
uvicorn app.main:app --reload --port 8000
```

The API documentation will be available at `http://127.0.0.1:8000/docs`.

## Running Tests

MarketPulse AI maintains a strict testing standard. To execute the test suite:
```bash
pytest
```
For verbose output and halting on failures:
```bash
pytest -x -v
```

## Project Structure

```
├── alembic/              # Database migration scripts
├── app/                  # Main application code
│   ├── api/              # FastAPI routers and dependencies
│   ├── core/             # Configuration, logging, errors
│   ├── models/           # SQLAlchemy ORM models
│   ├── repositories/     # Data access layer
│   ├── schemas/          # Pydantic validation schemas
│   └── services/         # Business logic (AI, delivery, ingestion)
├── data/                 # SQLite local data directory
├── tests/                # Test suite
└── pyproject.toml        # Project metadata and tooling config
```

## Roadmap & Future Plans

- Expand integration with specialized quantitative finance APIs.
- Enhance the Knowledge Graph with historical tracking of event impact correlation.
- Introduce user portfolio intelligence and personalized alerting rules.
- Deploy robust WebSocket endpoints for real-time dashboard streaming.

## License

This project is licensed under the MIT License - see the LICENSE file for details.

## Contributing

Contributions are welcome! Please ensure all code passes `black`, `ruff`, `mypy`, and the `pytest` suite before submitting a Pull Request.
