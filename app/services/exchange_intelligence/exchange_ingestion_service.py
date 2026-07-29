import hashlib
import json
from datetime import datetime, timezone
from typing import List

import structlog
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.event import Event, EventAttachment
from app.repositories.company_repository import CompanyRepository
from app.services.company_linking.company_resolver import CompanyResolverService
from app.services.exchange_intelligence.attachment_service import AttachmentService
from app.services.exchange_intelligence.clients.base import ExchangeClient

logger = structlog.get_logger(__name__)


class ExchangeIngestionService:
    """Orchestrates ingestion of announcements from multiple exchange clients."""

    def __init__(self, session: AsyncSession, clients: List[ExchangeClient]):
        self._session = session
        self._clients = clients
        self._attachment_service = AttachmentService()
        self._company_repo = CompanyRepository(session)
        self._company_resolver = CompanyResolverService(self._company_repo)

    def _generate_event_hash(self, exchange: str, announcement_id: str) -> str:
        """Generate a deterministic unique identifier for deduplication."""
        raw = f"{exchange}::{announcement_id}"
        return hashlib.sha256(raw.encode("utf-8")).hexdigest()

    async def _event_exists(self, event_hash: str) -> bool:
        """Check if an event with this hash already exists."""
        result = await self._session.execute(
            select(Event.id).where(Event.event_hash == event_hash)
        )
        return result.scalar_one_or_none() is not None

    async def run_ingestion(self) -> dict:
        """Run the ingestion pipeline for all configured exchanges."""
        metrics = {
            "fetched": 0,
            "inserted": 0,
            "skipped_duplicates": 0,
            "attachments_downloaded": 0,
            "failures": 0,
            "companies_linked": 0,
        }

        for client in self._clients:
            try:
                announcements = await client.fetch_latest_announcements()
                metrics["fetched"] += len(announcements)

                for ann in announcements:
                    try:
                        event_hash = self._generate_event_hash(
                            ann.exchange, ann.announcement_id
                        )

                        if await self._event_exists(event_hash):
                            metrics["skipped_duplicates"] += 1
                            continue

                        # Create Event
                        event = Event(
                            title=ann.title,
                            summary=ann.announcement_type,
                            content=ann.company_name,
                            link=ann.source_url,
                            source=f"{ann.exchange} Announcement",
                            published_at=(
                                ann.published_time.replace(tzinfo=timezone.utc)
                                if ann.published_time.tzinfo is None
                                else ann.published_time
                            ),
                            fetched_at=datetime.now(timezone.utc),
                            event_hash=event_hash,
                            raw_payload=json.dumps(ann.raw_payload),
                        )
                        self._session.add(event)
                        await self._session.flush()  # flush to get event.id

                        # Handle Attachments
                        for att_info in ann.attachments:
                            try:
                                (
                                    path,
                                    size,
                                ) = await self._attachment_service.download_attachment(
                                    att_info.file_url, att_info.file_name
                                )
                                attachment = EventAttachment(
                                    event_id=event.id,
                                    file_name=att_info.file_name,
                                    file_url=att_info.file_url,
                                    file_size_bytes=size,
                                    storage_path=path,
                                    content_type=(
                                        "application/pdf"
                                        if att_info.file_name.lower().endswith(".pdf")
                                        else "application/octet-stream"
                                    ),
                                )
                                self._session.add(attachment)
                                metrics["attachments_downloaded"] += 1
                            except Exception as e:
                                logger.warning(
                                    "exchange_attachment_failure",
                                    event_id=event.id,
                                    url=att_info.file_url,
                                    error=str(e),
                                )

                        # Resolve and Link Company
                        search_target = ann.ticker or ann.company_name
                        resolved = await self._company_resolver.resolve_company(
                            search_target
                        )

                        if resolved:
                            # Verify idempotency just in case
                            existing_link = await self._company_repo.get_event_company(
                                event.id, resolved.company.id
                            )
                            if not existing_link:
                                self._company_repo.create_event_company(
                                    event_id=event.id,
                                    company_id=resolved.company.id,
                                    confidence=(
                                        "exchange_provided"
                                        if ann.ticker
                                        else f"{resolved.confidence:.2f}"
                                    ),
                                    reason=(
                                        f"Detected via exchange"
                                        f" announcement metadata:"
                                        f" {search_target}"
                                        f" [{resolved.match_type}]"
                                    ),
                                )
                                metrics["companies_linked"] += 1

                        await self._session.commit()
                        metrics["inserted"] += 1

                        logger.debug(
                            "exchange_event_inserted",
                            exchange=ann.exchange,
                            announcement_id=ann.announcement_id,
                        )

                    except Exception as e:
                        await self._session.rollback()
                        metrics["failures"] += 1
                        logger.error(
                            "exchange_announcement_processing_failed",
                            exchange=ann.exchange,
                            error=str(e),
                        )

            except Exception as e:
                metrics["failures"] += 1
                logger.error(
                    "exchange_client_fetch_failed",
                    client=client.__class__.__name__,
                    error=str(e),
                )

        return metrics
