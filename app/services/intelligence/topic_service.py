import re

from app.models.intelligence import Topic

# Topic mappings: mapping a topic name to a list of regex patterns or keywords.
TOPIC_KEYWORDS = {
    "Interest Rates": [
        r"\binterest rates?\b",
        r"\brates? hike",
        r"\bhikes? rates?",
        r"\bfed rates?",
        r"\bbasis points?\b",
    ],
    "Inflation": [
        r"\binflation\b",
        r"\bcpi\b",
        r"\bconsumer price index",
        r"\bpce\b",
        r"\bprice pressures?\b",
    ],
    "Trade": [
        r"\btrade war",
        r"\bexports?\b",
        r"\bimports?\b",
        r"\btrade deficit\b",
        r"\btariffs?\b",
    ],
    "Tariffs": [r"\btariffs?\b", r"\bduties\b", r"\bimport tax"],
    "Banking": [
        r"\bbanks?\b",
        r"\blending\b",
        r"\bdeposits?\b",
        r"\bnbfc\b",
        r"\bbanking sector\b",
    ],
    "Energy": [r"\boil\b", r"\bcrude\b", r"\bgas\b", r"\benergy\b", r"\brenewables?\b"],
    "Defence": [
        r"\bdefence\b",
        r"\bmilitary\b",
        r"\bweapons?\b",
        r"\baerospace\b",
        r"\bdefense\b",
    ],
    "Technology": [
        r"\btech\b",
        r"\btechnology\b",
        r"\bsoftware\b",
        r"\bai\b",
        r"\bcloud\b",
    ],
    "Semiconductors": [r"\bsemiconductors?\b", r"\bchips?\b", r"\bfab\b"],
    "Exports": [r"\bexports?\b"],
    "Imports": [r"\bimports?\b"],
    "Employment": [
        r"\bjobs?\b",
        r"\bemployment\b",
        r"\bunemployment\b",
        r"\bpayroll\b",
        r"\bhirings?\b",
    ],
    "Monetary Policy": [
        r"\bmonetary policy\b",
        r"\bquantitative easing\b",
        r"\bqe\b",
        r"\bcentral bank\b",
    ],
    "Fiscal Policy": [
        r"\bfiscal policy\b",
        r"\btaxation\b",
        r"\bgovernment spending\b",
    ],
    "Liquidity": [r"\bliquidity\b", r"\bmoney supply\b", r"\bm2\b"],
    "Geopolitics": [r"\bgeopolitics\b", r"\bwar\b", r"\bconflict\b", r"\bsanctions?\b"],
    "Taxation": [
        r"\btaxes\b",
        r"\btaxation\b",
        r"\bcorporate tax\b",
        r"\bincome tax\b",
    ],
    "Manufacturing": [r"\bmanufacturing\b", r"\bfactories\b", r"\bpmi\b"],
    "Regulation": [r"\bregulation\b", r"\bsec\b", r"\bantitrust\b", r"\bcompliance\b"],
    "Corporate Governance": [
        r"\bboard of directors\b",
        r"\bshareholders\b",
        r"\bgovernance\b",
    ],
}


class TopicService:
    """Service to deterministically classify events into topics."""

    def __init__(self) -> None:
        self.compiled_rules = {}
        for topic_name, patterns in TOPIC_KEYWORDS.items():
            self.compiled_rules[topic_name] = [
                re.compile(p, re.IGNORECASE) for p in patterns
            ]

    def classify_text(self, text: str, db_topics: list[Topic]) -> list[Topic]:
        """Classify a given text into a list of DB Topic objects.

        Args:
            text: The text to classify.
            db_topics: List of topics loaded from the database.

        Returns:
            List of Topic objects that match the text.
        """
        if not text:
            return []

        matched_topic_names = set()
        for topic_name, regexes in self.compiled_rules.items():
            for regex in regexes:
                if regex.search(text):
                    matched_topic_names.add(topic_name)
                    break

        results = []
        for topic in db_topics:
            if topic.name in matched_topic_names:
                results.append(topic)

        return results
