from typing import List, Optional

from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.base import get_session
from app.schemas.search import SearchResponse
from app.services.search_service import SearchService

router = APIRouter(tags=["search"])


@router.get("/search", response_model=SearchResponse)
async def search_endpoint(
    query: str = Query(..., min_length=1, description="Search query"),
    limit: int = Query(default=20, ge=1, le=100, description="Maximum total results"),
    types: Optional[List[str]] = Query(
        default=None, description="Filter by types (e.g. company, event, sector, topic)"
    ),
    session: AsyncSession = Depends(get_session),
):
    """Unified deterministic search across companies, events, sectors, and topics."""
    svc = SearchService(session)
    return await svc.search(query=query, limit=limit, types=types)
