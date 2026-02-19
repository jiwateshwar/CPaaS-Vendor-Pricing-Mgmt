"""
Country name normalization and fuzzy matching utilities.
"""
import logging
from difflib import SequenceMatcher, get_close_matches
from typing import List, Tuple, Optional

logger = logging.getLogger(__name__)


def similarity_score(a: str, b: str) -> float:
    """Return a similarity ratio between two strings (0.0 to 1.0)."""
    return SequenceMatcher(None, a.lower().strip(), b.lower().strip()).ratio()


def find_country_suggestions(
    raw_name: str,
    known_countries: List[str],
    top_n: int = 5,
    min_score: float = 0.4,
) -> List[Tuple[str, float]]:
    """
    Find top-N fuzzy matches for a raw country name against known countries.

    Returns a list of (country_name, score) tuples sorted by score descending.
    """
    raw_lower = raw_name.lower().strip()
    scores = []

    for country in known_countries:
        country_lower = country.lower().strip()
        score = similarity_score(raw_lower, country_lower)

        # Boost exact prefix match
        if country_lower.startswith(raw_lower) or raw_lower.startswith(country_lower):
            score = min(1.0, score + 0.2)

        # Boost exact word match
        raw_words = set(raw_lower.split())
        country_words = set(country_lower.split())
        if raw_words & country_words:
            score = min(1.0, score + 0.1)

        if score >= min_score:
            scores.append((country, score))

    scores.sort(key=lambda x: x[1], reverse=True)
    return scores[:top_n]


def normalize_country_name(name: str) -> str:
    """Basic normalization: strip, title-case."""
    if not name:
        return ""
    return name.strip().title()


def is_exact_match(raw_name: str, known_names: List[str]) -> Optional[str]:
    """
    Check if raw_name exactly matches (case-insensitive) any known name.
    Returns the matched normalized name or None.
    """
    raw_lower = raw_name.lower().strip()
    for name in known_names:
        if name.lower().strip() == raw_lower:
            return name
    return None
