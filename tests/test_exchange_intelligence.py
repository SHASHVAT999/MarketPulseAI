from datetime import datetime

import pytest
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.event import Event
from app.models.intelligence import Company
from app.repositories.company_repository import CompanyRepository
from app.services.exchange_intelligence.announcement_parser import (
    parse_bse_announcement,
    parse_nse_announcement,
)
from app.services.exchange_intelligence.clients.base import ExchangeClient
from app.services.exchange_intelligence.exchange_ingestion_service import (
    ExchangeIngestionService,
)
from app.services.exchange_intelligence.schemas import (
    ExchangeAnnouncement,
)


def test_nse_parser():
    raw = {
        "symbol": "RELIANCE",
        "companyName": "Reliance Industries Limited",
        "anDt": "14-Jul-2026 15:30:00",
        "desc": "Board Meeting",
        "smName": "Meeting",
        "attchmntFile": "/corporate/announcement.pdf",
        "seqId": 12345,
    }
    ann = parse_nse_announcement(raw)
    assert ann.exchange == "NSE"
    assert ann.ticker == "RELIANCE"
    assert ann.company_name == "Reliance Industries Limited"
    assert ann.title == "Board Meeting"
    assert ann.announcement_type == "Meeting"
    assert ann.announcement_id == "12345"
    assert len(ann.attachments) == 1
    assert (
        ann.attachments[0].file_url
        == "https://www.nseindia.com/corporate/announcement.pdf"
    )


def test_bse_parser():
    raw = {
        "SCRIP_CD": "500325",
        "SLONGNAME": "RELIANCE INDUSTRIES LTD.",
        "NEWS_DT": "2026-07-14T15:30:00",
        "NEWSSUB": "Board Meeting",
        "CATEGORYNAME": "Meeting",
        "ATTACHMENTNAME": "announcement.pdf",
        "NEWSID": "bse-123",
    }
    ann = parse_bse_announcement(raw)
    assert ann.exchange == "BSE"
    assert ann.ticker == "500325"
    assert ann.company_name == "RELIANCE INDUSTRIES LTD."
    assert ann.title == "Board Meeting"
    assert ann.announcement_id == "bse-123"
    assert len(ann.attachments) == 1
    assert (
        ann.attachments[0].file_url
        == "https://www.bseindia.com/xml-data/corpfiling/AttachLive/announcement.pdf"
    )


class MockExchangeClient(ExchangeClient):
    def __init__(self, announcements):
        self.announcements = announcements

    async def fetch_latest_announcements(self):
        return self.announcements


@pytest.mark.asyncio
async def test_exchange_ingestion_service(db_session: AsyncSession):
    # Setup company
    repo = CompanyRepository(db_session)
    c1 = Company(ticker="RELIANCE", name="Reliance Industries Limited", aliases=[])
    db_session.add(c1)
    await db_session.commit()

    ann = ExchangeAnnouncement(
        exchange="NSE",
        announcement_id="mock-123",
        company_name="Reliance Industries Limited",
        ticker="RELIANCE",
        title="Mock Test Announcement",
        published_time=datetime.utcnow(),
        source_url="http://example.com",
        attachments=[],
    )

    client = MockExchangeClient([ann])
    service = ExchangeIngestionService(db_session, [client])

    metrics = await service.run_ingestion()
    assert metrics["fetched"] == 1
    assert metrics["inserted"] == 1
    assert metrics["companies_linked"] == 1
    assert metrics["skipped_duplicates"] == 0

    # Verify Event creation
    res = await db_session.execute(
        select(Event).where(Event.title == "Mock Test Announcement")
    )
    event = res.scalar_one_or_none()
    assert event is not None
    assert event.source == "NSE Announcement"

    # Verify Company Link
    link = await repo.get_event_company(event.id, c1.id)
    assert link is not None
    assert link.confidence == "exchange_provided"

    # Run again - should skip
    metrics2 = await service.run_ingestion()
    assert metrics2["fetched"] == 1
    assert metrics2["inserted"] == 0
    assert metrics2["skipped_duplicates"] == 1
