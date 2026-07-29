import time
from typing import Any, Dict

import structlog
from sqlalchemy.ext.asyncio import AsyncSession

from app.repositories.company_repository import CompanyRepository
from app.services.company_import.alias_generator import generate_aliases
from app.services.company_import.nse_client import NSEClient, NSEClientError

logger = structlog.get_logger(__name__)


class CompanyImportService:
    """Orchestrates the company import pipeline."""

    def __init__(self, session: AsyncSession):
        self._session = session
        self._client = NSEClient()
        self._repository = CompanyRepository(session)

    async def import_nse_companies(self) -> Dict[str, Any]:
        """Download and upsert all listed companies from NSE.

        Ensures the import process is resilient to individual company failures.
        Returns a summary dictionary of metrics.
        """
        start_time = time.monotonic()
        await logger.ainfo("company_import_started")

        metrics = {
            "downloaded": 0,
            "inserted": 0,
            "updated": 0,
            "skipped": 0,
            "failed": 0,
            "duration_seconds": 0.0,
        }

        try:
            companies = await self._client.fetch_listed_companies()
            metrics["downloaded"] = len(companies)
        except NSEClientError as e:
            await logger.aerror("nse_client_fetch_failed", error=str(e))
            metrics["duration_seconds"] = round(time.monotonic() - start_time, 2)
            return metrics

        # Deduplicate incoming payload by symbol in-memory
        unique_companies = {}
        for company in companies:
            if company.symbol not in unique_companies:
                unique_companies[company.symbol] = company
            else:
                metrics["skipped"] += 1

        for symbol, company in unique_companies.items():
            try:
                aliases = generate_aliases(company.name, company.symbol)

                _, is_new = await self._repository.upsert_company(
                    ticker=company.symbol,
                    name=company.name,
                    isin=company.isin,
                    exchange="NSE",
                    aliases=aliases,
                )

                if is_new:
                    metrics["inserted"] += 1
                else:
                    metrics["updated"] += 1

            except Exception as e:
                metrics["failed"] += 1
                await logger.aerror(
                    "company_upsert_failed", symbol=company.symbol, error=str(e)
                )
                continue

        # Commit all successful upserts
        try:
            await self._session.commit()
        except Exception as e:
            await self._session.rollback()
            await logger.aerror("company_import_commit_failed", error=str(e))
            raise

        metrics["duration_seconds"] = round(time.monotonic() - start_time, 2)

        await logger.ainfo(
            "company_import_completed",
            downloaded=metrics["downloaded"],
            inserted=metrics["inserted"],
            updated=metrics["updated"],
            skipped=metrics["skipped"],
            failed=metrics["failed"],
            duration_seconds=metrics["duration_seconds"],
        )

        return metrics
