# Changelog

All notable changes to **MarketPulse AI** will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.0.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [v0.4.0] - 2026-07-29

This release adds company intelligence, exchange data integration, full-text search, and a complete frontend application.

### Added
- **Company Intelligence Service:** Per-company market intelligence aggregation combining event linkage with AI reasoning outputs. Computes directional impact, drivers, confidence scores, and overall assessment (Bullish/Bearish/Mixed/Neutral).
- **Company Import Pipeline:** NSE company data import with alias generation and automated event linking.
- **Exchange Intelligence Framework:** NSE/BSE client architecture for corporate announcement ingestion with attachment handling.
- **Search Service:** Full-text search across events and companies with filtering and fuzzy matching.
- **Public API Endpoints:** `/companies/{identifier}/intelligence`, `/search` routes for frontend consumption.
- **Frontend Application:** Next.js dashboard with event feed, event intelligence detail pages, company intelligence views, search/explore, and home dashboard with market snapshot.
- **AI Schema Expansion:** Added `market_outlook`, `time_horizon`, `confidence`, `priority`, `biggest_takeaway`, `things_to_watch`, `affected_sectors`, and company directional impact fields to the reasoning output.
- **Database Migration:** Added ISIN field to company model.
- **Documentation:** API reference, production readiness assessment, architecture overview.

### Changed
- Expanded AI prompt templates to generate explicit market outlook and company categorization fields.
- Updated mock provider to return the expanded reasoning schema.
- Improved RSS scheduler with better error handling.
- Updated architecture documentation to reflect current system state.

### Removed
- Removed `merged_prompts.txt` (dead artifact from earlier development).
- Cleaned up AI sprint planning documents and one-off test scripts.

## [v0.3.0] - Production Candidate

This release marks the stabilization of MarketPulse AI after completing structural architecture refactoring, rigorous verification, and technical debt elimination.

### Added
- **Knowledge Graph:** Automatic entity extraction, geopolitical mapping, and relationship modeling from ingested events.
- **AI Reasoning Engine:** Integrated robust reasoning using Groq and Gemini providers, capable of analyzing sentiment, market impact, and extracting bullish/bearish signals.
- **Historical Validation:** Integrated telemetry to track long-term validity of extracted signals against actual market movements.
- **Notification System:** Reliable multi-channel delivery engine featuring rule-based routing, templated formatting, and automated retry mechanisms.
- **Authentication:** JWT-based secure authentication for the admin panel alongside comprehensive audit logging.

### Changed
- **Architecture Refactor:** Decoupled tight dependencies, consolidated duplicated repository models, and simplified the asynchronous core execution pathways.
- **RSS Ingestion:** Enhanced asynchronous feed fetching and parsing for increased robustness and lower latency.
- **Project Branding:** Rebranded globally to **MarketPulse AI** in preparation for public release.

### Fixed
- Fully restored system test coverage (258 passing tests) and strictly enforced static analysis (mypy, ruff, black) following the architectural pivot.
- Fixed asyncio loop collision warnings during Alembic migration testing.
- Resolved type-checking errors in dependency injection pathways and configuration models.
- Removed unused dependencies and dead artifacts.
- Added public read-only frontend APIs for intelligence and reasoning.
- Fixed `passlib`/`bcrypt` test environment compatibility.
- Fixed `datetime.utcnow()` deprecations across `security.py` and `audit.py`.
- Fixed missing authentication dependency on `GET /admin/relationship-validation/{id}`.
