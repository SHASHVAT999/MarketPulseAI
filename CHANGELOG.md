# Changelog

All notable changes to **MarketPulse AI** will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.0.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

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
- **Verification & Technical Debt:** Fully restored system test coverage (258 passing tests) and strictly enforced static analysis (mypy, ruff, black) following the architectural pivot.
- Fixed asyncio loop collision warnings during Alembic migration testing.
- Resolved type-checking errors in dependency injection pathways and configuration models.
