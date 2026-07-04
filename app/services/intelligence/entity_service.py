import spacy
import structlog
from rapidfuzz import fuzz, process

from app.models.intelligence import Entity

logger = structlog.get_logger(__name__)

# Load spacy model globally
try:
    nlp = spacy.load("en_core_web_sm")
except OSError:
    logger.error("spacy_model_not_found", model="en_core_web_sm")
    raise RuntimeError(
        "spaCy model 'en_core_web_sm' is not installed. Startup validation should have caught this."  # noqa: E501
    )


class EntityService:
    """Handles deterministic extraction and mapping of entities."""

    def extract_raw_entities(self, text: str) -> list[str]:
        """Extract named entities from raw text using spaCy.

        Focuses on ORG, PERSON, GPE, FAC, LOC.
        """
        if not text:
            return []

        doc = nlp(text)
        valid_labels = {"ORG", "PERSON", "GPE", "FAC", "LOC"}
        spans = set()

        for ent in doc.ents:
            if ent.label_ in valid_labels:
                clean_text = ent.text.strip().replace("\n", " ")
                if len(clean_text) > 2:
                    spans.add(clean_text)

        return list(spans)

    def map_entities(
        self, extracted_spans: list[str], db_entities: list[Entity]
    ) -> list[tuple[Entity, str, str]]:
        """Map raw string spans to predefined database entities.

        Returns:
            A list of tuples: (Entity, confidence_string, matched_span).
            Confidence is one of 'exact_match', 'alias_match', 'fuzzy_match'.
        """
        results = []

        exact_lookup: dict[str, Entity] = {e.name.lower(): e for e in db_entities}
        alias_lookup: dict[str, Entity] = {}
        for e in db_entities:
            if e.aliases:
                for a in e.aliases:
                    alias_lookup[a.lower()] = e

        for span in extracted_spans:
            lower_span = span.lower()

            # 1. Exact Name Match
            if lower_span in exact_lookup:
                results.append((exact_lookup[lower_span], "exact_match", span))
                continue

            # 2. Exact Alias Match
            if lower_span in alias_lookup:
                results.append((alias_lookup[lower_span], "alias_match", span))
                continue

            # 3. Fuzzy Match
            choices = list(exact_lookup.keys()) + list(alias_lookup.keys())
            if choices:
                match = process.extractOne(lower_span, choices, scorer=fuzz.WRatio)
                if match and match[1] >= 90.0:  # 90% similarity threshold
                    matched_str = str(match[0])
                    if matched_str in exact_lookup:
                        results.append((exact_lookup[matched_str], "fuzzy_match", span))
                    else:
                        results.append((alias_lookup[matched_str], "fuzzy_match", span))

        # Deduplicate to ensure we don't map the same entity twice
        unique_results = {}
        for ent, conf, span in results:
            if ent.id not in unique_results:
                unique_results[ent.id] = (ent, conf, span)
            else:
                existing_conf = unique_results[ent.id][1]
                # Upgrade confidence to exact if possible
                if conf == "exact_match" and existing_conf != "exact_match":
                    unique_results[ent.id] = (ent, conf, span)

        return list(unique_results.values())
