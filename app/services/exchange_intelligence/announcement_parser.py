from datetime import datetime
from typing import Any, Dict

from dateutil import parser as date_parser  # type: ignore[import-untyped]

from app.services.exchange_intelligence.schemas import (
    AttachmentInfo,
    ExchangeAnnouncement,
)


def parse_nse_announcement(raw_data: Dict[str, Any]) -> ExchangeAnnouncement:
    """Parse a single raw JSON dict from NSE into an ExchangeAnnouncement."""
    # NSE typically uses "symbol" and "companyName"
    ticker = raw_data.get("symbol", "").strip() or None
    company_name = (
        raw_data.get("companyName", "").strip() or ticker or "Unknown Company"
    )

    # "anDt" or "date" for published time
    raw_date = raw_data.get("anDt") or raw_data.get("date")
    try:
        published_time = date_parser.parse(raw_date) if raw_date else datetime.utcnow()
    except Exception:
        published_time = datetime.utcnow()

    title = raw_data.get("desc", "").strip() or raw_data.get("subject", "No Title")
    announcement_type = raw_data.get("smName", "").strip() or None

    # NSE announcements might have an attachment url under "attchmntFile"
    attachments = []
    attachment_url = raw_data.get("attchmntFile")
    if attachment_url and isinstance(attachment_url, str):
        # Ensure it's absolute
        if not attachment_url.startswith("http"):
            attachment_url = f"https://www.nseindia.com{attachment_url}"

        file_name = attachment_url.split("/")[-1] or "attachment.pdf"
        attachments.append(AttachmentInfo(file_name=file_name, file_url=attachment_url))

    announcement_id = str(
        raw_data.get("seqId") or raw_data.get("id") or hash(title + str(raw_date))
    )

    return ExchangeAnnouncement(
        exchange="NSE",
        announcement_id=announcement_id,
        company_name=company_name,
        ticker=ticker,
        announcement_type=announcement_type,
        title=title,
        published_time=published_time,
        source_url="https://www.nseindia.com/companies-listing/corporate-filings-announcements",
        attachments=attachments,
        raw_payload=raw_data,
    )


def parse_bse_announcement(raw_data: Dict[str, Any]) -> ExchangeAnnouncement:
    """Parse a single raw JSON dict from BSE into an ExchangeAnnouncement."""
    ticker = str(raw_data.get("SCRIP_CD", "")).strip() or None
    company_name = raw_data.get("SLONGNAME", "").strip() or ticker or "Unknown Company"

    raw_date = raw_data.get("DT_TM") or raw_data.get("NEWS_DT")
    try:
        published_time = date_parser.parse(raw_date) if raw_date else datetime.utcnow()
    except Exception:
        published_time = datetime.utcnow()

    title = raw_data.get("NEWSSUB", "").strip() or "No Title"
    announcement_type = raw_data.get("CATEGORYNAME", "").strip() or None

    attachments = []
    attachment_path = raw_data.get("ATTACHMENTNAME")
    if attachment_path and isinstance(attachment_path, str) and attachment_path.strip():
        # BSE attachments are hosted on bseindia.com
        # under xml-data/corpfiling/AttachLive/ or similar.
        attachment_url = (
            f"https://www.bseindia.com/xml-data/corpfiling/AttachLive/{attachment_path}"
        )
        attachments.append(
            AttachmentInfo(file_name=attachment_path, file_url=attachment_url)
        )

    announcement_id = str(raw_data.get("NEWSID") or hash(title + str(raw_date)))

    return ExchangeAnnouncement(
        exchange="BSE",
        announcement_id=announcement_id,
        company_name=company_name,
        ticker=ticker,
        announcement_type=announcement_type,
        title=title,
        published_time=published_time,
        source_url="https://www.bseindia.com/corporates/ann.html",
        attachments=attachments,
        raw_payload=raw_data,
    )
