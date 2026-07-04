from rapidfuzz import fuzz, process

from app.models.intelligence import Company, Sector


class ClassificationService:
    """Map raw text spans and sectors to specific companies."""

    def map_companies(
        self,
        extracted_spans: list[str],
        inferred_sectors: list[Sector],
        db_companies: list[Company],
    ) -> list[tuple[Company, str, str]]:
        """Map extracted text spans to Company entities.

        Args:
            extracted_spans: List of named entity spans from text.
            inferred_sectors: List of mapped sectors for context boosting.
            db_companies: List of all companies from the database.

        Returns:
            A list of tuples: (Company, confidence_string, matched_span).
        """
        results = []

        exact_lookup: dict[str, Company] = {c.name.lower(): c for c in db_companies}
        ticker_lookup: dict[str, Company] = {c.ticker.lower(): c for c in db_companies}
        alias_lookup: dict[str, Company] = {}

        for c in db_companies:
            if c.aliases:
                for a in c.aliases:
                    alias_lookup[a.lower()] = c

        sector_ids = {s.id for s in inferred_sectors}

        for span in extracted_spans:
            lower_span = span.lower()

            # Exact Ticker Match (e.g., "$AAPL" -> "aapl")
            clean_ticker = lower_span.replace("$", "")
            if clean_ticker in ticker_lookup:
                results.append(
                    (ticker_lookup[clean_ticker], "exact_ticker_match", span)
                )
                continue

            # Exact Name Match
            if lower_span in exact_lookup:
                results.append((exact_lookup[lower_span], "exact_match", span))
                continue

            # Exact Alias Match
            if lower_span in alias_lookup:
                results.append((alias_lookup[lower_span], "alias_match", span))
                continue

            # Fuzzy Match
            choices = list(exact_lookup.keys()) + list(alias_lookup.keys())
            if choices:
                match = process.extractOne(lower_span, choices, scorer=fuzz.WRatio)
                if match and match[1] >= 90.0:
                    matched_str = str(match[0])
                    matched_company = exact_lookup.get(matched_str) or alias_lookup.get(
                        matched_str
                    )

                    if matched_company:
                        # Contextual boosting if company belongs to an inferred sector
                        if matched_company.sector_id in sector_ids:
                            results.append(
                                (matched_company, "fuzzy_match_sector_boost", span)
                            )
                        else:
                            results.append((matched_company, "fuzzy_match", span))

        # Deduplicate, prioritizing exact matches
        unique_results = {}
        for comp, conf, span in results:
            if comp.id not in unique_results:
                unique_results[comp.id] = (comp, conf, span)
            else:
                existing_conf = unique_results[comp.id][1]
                if "exact" in conf and "exact" not in existing_conf:
                    unique_results[comp.id] = (comp, conf, span)

        return list(unique_results.values())
