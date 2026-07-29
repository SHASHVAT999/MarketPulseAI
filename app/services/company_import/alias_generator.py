import re
from typing import List

# Common suffixes ordered to prevent partial matches
# (e.g., "Private Limited" before "Limited")
COMMON_SUFFIXES = [
    r"\bprivate limited\b",
    r"\bpvt\.?\s*ltd\.?(?:\b|$)",
    r"\bpvt\b",
    r"\blimited\b",
    r"\bltd\.?(?:\b|$)",
    r"\bcorporation\b",
    r"\bcorp\.?(?:\b|$)",
    r"\bincorporated\b",
    r"\binc\.?(?:\b|$)",
    r"\bplc\b",
    r"\bcompany\b",
    r"\bco\.?(?:\b|$)",
]

# Words that should never be standalone aliases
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
}

SUFFIX_PATTERN = re.compile(r"(" + "|".join(COMMON_SUFFIXES) + r")\s*$", re.IGNORECASE)


def generate_aliases(name: str, ticker: str) -> List[str]:
    """
    Generate an intelligent set of aliases for a given company.

    Rules:
    1. Always include the original name.
    2. Include a cleaned name without common corporate suffixes.
    3. Include the first substantive word of the cleaned name if it's distinct.
    4. Always include the ticker symbol.
    """
    aliases = set()

    # 1. Original Name
    original_name = name.strip()
    if original_name:
        aliases.add(original_name)

    # 2. Ticker
    ticker_clean = ticker.strip().upper()
    if ticker_clean:
        aliases.add(ticker_clean)

    # 3. Cleaned Name
    cleaned_name = SUFFIX_PATTERN.sub("", original_name).strip()

    # Remove any trailing punctuation like commas that might precede a suffix
    cleaned_name = re.sub(r"[,.-]+$", "", cleaned_name).strip()

    if cleaned_name and cleaned_name.lower() != original_name.lower():
        aliases.add(cleaned_name)

    # 4. First substantive word (heuristic for companies like "Reliance Industries")
    if cleaned_name:
        words = cleaned_name.split()
        if len(words) > 1:
            first_word = words[0]
            if len(first_word) > 2 and first_word.lower() not in STOP_WORDS:
                aliases.add(first_word)

    # Final filter to remove anything too short (unless it's the exact ticker)
    # and strictly remove standalone stop words.
    filtered_aliases = set()
    for alias in aliases:
        if alias.lower() in STOP_WORDS:
            continue
        if len(alias) < 3 and alias != ticker_clean:
            continue
        filtered_aliases.add(alias)

    # Return as sorted list for determinism
    return sorted(list(filtered_aliases))
