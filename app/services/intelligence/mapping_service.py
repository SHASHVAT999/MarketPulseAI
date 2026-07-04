from app.models.intelligence import Sector, Topic

# Deterministic mappings from Topic to Sectors
TOPIC_TO_SECTORS = {
    "Interest Rates": ["Banking", "NBFC", "Real Estate", "Auto"],
    "Inflation": ["FMCG", "Retail", "Energy"],
    "Energy": [
        "Energy",
        "Oil & Gas",
        "Power",
        "Renewables",
        "Chemicals",
        "Paints",
        "Aviation",
    ],
    "Defence": ["Defence", "Aerospace"],
    "Technology": ["Technology", "IT Services"],
    "Semiconductors": ["Semiconductors", "Electronics"],
    "Tariffs": ["Steel", "Auto", "Metals", "Exporters"],
    "Trade": ["Logistics", "Shipping", "Ports", "Exporters"],
}


class MappingService:
    """Service to deterministically infer sectors from topics."""

    def infer_sectors(
        self, topics: list[Topic], db_sectors: list[Sector]
    ) -> list[Sector]:
        """Infer sectors based on matched topics.

        Args:
            topics: List of topics found in the event.
            db_sectors: List of all sectors loaded from the database.

        Returns:
            List of Sector objects that map to the topics.
        """
        if not topics:
            return []

        inferred_sector_names = set()
        for topic in topics:
            if topic.name in TOPIC_TO_SECTORS:
                inferred_sector_names.update(TOPIC_TO_SECTORS[topic.name])

        results = []
        for sector in db_sectors:
            if sector.name in inferred_sector_names:
                results.append(sector)

        return results
