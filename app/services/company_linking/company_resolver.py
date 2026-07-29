import re
from dataclasses import dataclass
from typing import Optional

from rapidfuzz import fuzz, process

from app.core.config.settings import get_settings
from app.models.intelligence import Company
from app.repositories.company_repository import CompanyRepository

# Stop words to strip out for normalized matching
STOP_WORDS = {
    "the",
    "a",
    "an",
    "sri",
    "shri",
    "india",
    "company",
    "limited",
    "corp",
    "corporation",
    "inc",
    "ltd",
    "private",
    "pvt",
    "plc",
    "co",
}


@dataclass
class ResolvedCompany:
    company: Company
    confidence: float
    match_type: str


class CompanyResolverService:
    """In-memory resolver for mapping AI-detected company strings to Company records.

    Implements an application-level singleton cache so companies are fetched once
    during the application lifetime across multiple ingestion events.
    """

    # Class-level cache shared across all instances
    _companies_cache: list[Company] = []
    _is_loaded: bool = False

    def __init__(self, repository: CompanyRepository):
        self._repository = repository
        self._settings = get_settings()

    async def _load_companies(self) -> None:
        """Fetch all companies into the global class cache if not already loaded."""
        if not CompanyResolverService._is_loaded:
            CompanyResolverService._companies_cache = (
                await self._repository.get_all_companies()
            )
            CompanyResolverService._is_loaded = True

    @classmethod
    def force_refresh_cache(cls) -> None:
        """Force the cache to be reloaded on the next resolution."""
        cls._is_loaded = False
        cls._companies_cache = []

    def _normalize_name(self, name: str) -> str:
        """Normalize: lowercase, strip punctuation, remove stop words."""
        clean = re.sub(r"[^\w\s]", " ", name.lower())
        words = clean.split()
        filtered = [w for w in words if w not in STOP_WORDS]
        return " ".join(filtered).strip()

    async def resolve_company(self, company_str: str) -> Optional[ResolvedCompany]:
        """Resolve a raw company string to a Company entity.

        Cascade: Exact Ticker -> Exact Name -> Exact Alias -> Normalized Name -> Fuzzy.
        """
        if not company_str or len(company_str.strip()) < 2:
            return None

        await self._load_companies()
        companies = CompanyResolverService._companies_cache

        target = company_str.strip()
        target_lower = target.lower()
        target_norm = self._normalize_name(target)

        # 1. Exact Ticker Match
        for company in companies:
            if company.ticker.lower() == target_lower:
                return ResolvedCompany(
                    company=company, confidence=100.0, match_type="exact_ticker"
                )

        # 2. Exact Name Match
        for company in companies:
            if company.name.lower() == target_lower:
                return ResolvedCompany(
                    company=company, confidence=100.0, match_type="exact_name"
                )

        # 3. Exact Alias Match
        for company in companies:
            if company.aliases:
                for alias in company.aliases:
                    if alias.lower() == target_lower:
                        return ResolvedCompany(
                            company=company, confidence=100.0, match_type="exact_alias"
                        )

        # 4. Normalized Match
        if target_norm:
            for company in companies:
                comp_norm = self._normalize_name(company.name)
                if comp_norm == target_norm:
                    return ResolvedCompany(
                        company=company, confidence=100.0, match_type="normalized_name"
                    )
                if company.aliases:
                    for alias in company.aliases:
                        if self._normalize_name(alias) == target_norm:
                            return ResolvedCompany(
                                company=company,
                                confidence=100.0,
                                match_type="normalized_alias",
                            )

        # 5. Fuzzy Match
        # Skip fuzzy matching for tickers, abbreviations,
        # or strings < 5 chars
        if len(target) < 5 or target.isupper():
            return None

        if target_norm and len(target_norm) >= 5:
            choices = {}
            for company in companies:
                comp_norm = self._normalize_name(company.name)
                if comp_norm and len(comp_norm) >= 5:
                    choices[comp_norm] = company
                if company.aliases:
                    for alias in company.aliases:
                        alias_norm = self._normalize_name(alias)
                        if alias_norm and len(alias_norm) >= 5:
                            choices[alias_norm] = company

            if choices:
                result = process.extractOne(
                    target_norm,
                    choices.keys(),
                    scorer=fuzz.WRatio,
                    score_cutoff=self._settings.FUZZY_MATCH_THRESHOLD,
                )

                if result:
                    best_match_str, score, _ = result
                    return ResolvedCompany(
                        company=choices[best_match_str],
                        confidence=score,
                        match_type="fuzzy",
                    )

        return None
