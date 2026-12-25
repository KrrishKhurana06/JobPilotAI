"""Job normalization and duplicate detection.

Standardizes raw job data into consistent records and detects duplicates
across sources using fuzzy matching on title, company, and description.

All functions are deterministic and rule-based. No candidate data is ever
invented — missing fields remain null/empty.
"""

from __future__ import annotations

import hashlib
import re
from difflib import SequenceMatcher
from typing import Any, Dict, List, Optional, Tuple
from datetime import datetime, timezone

# ---------------------------------------------------------------------------
# Company normalization
# ---------------------------------------------------------------------------

_COMPANY_SUFFIXES = [
    "inc", "incorporated", "llc", "ltd", "limited", "corp", "corporation",
    "co", "company", "plc", "pvt", "private", "llp", "lp", "llc",
    "technologies", "tech", "systems", "solutions", "services",
    "india", "indian", "global", "international",
]

_COMPANY_STOPWORDS = set(_COMPANY_SUFFIXES)


def normalize_company_name(name: Optional[str]) -> str:
    """Normalize a company name for comparison.

    - Lowercases
    - Removes punctuation and common legal suffixes
    - Collapses whitespace
    Returns a canonical key suitable for duplicate detection. The original
    name is always preserved in the database.
    """
    if not name:
        return ""
    s = name.lower().strip()
    s = re.sub(r"[^\w\s]", " ", s)
    tokens = [t for t in s.split() if t not in _COMPANY_STOPWORDS]
    return " ".join(tokens)


def normalize_location(location: Optional[str]) -> Optional[str]:
    """Normalize a location string (trim, collapse whitespace)."""
    if not location:
        return None
    return re.sub(r"\s+", " ", location).strip()


def normalize_country(country: Optional[str]) -> Optional[str]:
    """Normalize a country code or name to uppercase ISO-ish code."""
    if not country:
        return None
    s = country.strip().upper()
    # Common mappings
    mapping = {
        "INDIA": "IN", "UNITED STATES": "US", "USA": "US", "UNITED KINGDOM": "GB",
        "UK": "GB", "CANADA": "CA", "AUSTRALIA": "AU", "GERMANY": "DE",
        "FRANCE": "FR", "NETHERLANDS": "NL", "SINGAPORE": "SG",
        "UNITED ARAB EMIRATES": "AE", "REMOTE": "REMOTE",
    }
    return mapping.get(s, s[:2] if len(s) >= 2 else s)


# ---------------------------------------------------------------------------
# Similarity helpers
# ---------------------------------------------------------------------------

def _similarity(a: Optional[str], b: Optional[str]) -> float:
    """SequenceMatcher similarity ratio between two strings (0.0 to 1.0)."""
    if not a or not b:
        return 0.0
    return SequenceMatcher(None, a.lower(), b.lower()).ratio()


def _title_similarity(t1: str, t2: str) -> float:
    return _similarity(t1, t2)


def _company_similarity(c1: str, c2: str) -> float:
    n1 = normalize_company_name(c1)
    n2 = normalize_company_name(c2)
    if not n1 or not n2:
        return _similarity(c1, c2)
    return _similarity(n1, n2)


def _description_similarity(d1: str, d2: str) -> float:
    if not d1 or not d2:
        return 0.0
    # Compare first 1000 chars for speed
    return _similarity(d1[:1000], d2[:1000])


# ---------------------------------------------------------------------------
# Duplicate detection
# ---------------------------------------------------------------------------

class DuplicateDetector:
    """Detects duplicate job listings across sources.

    Uses a weighted similarity score combining:
    - Title similarity (high weight)
    - Company similarity (high weight)
    - Description similarity (medium weight)
    - Location similarity (low weight)

    A pair is considered duplicate if the combined score exceeds the
    threshold.
    """

    def __init__(
        self,
        title_threshold: float = 0.85,
        company_threshold: float = 0.80,
        description_threshold: float = 0.75,
        combined_threshold: float = 0.70,
    ):
        self.title_threshold = title_threshold
        self.company_threshold = company_threshold
        self.description_threshold = description_threshold
        self.combined_threshold = combined_threshold

    def is_duplicate(
        self,
        job_a: Dict[str, Any],
        job_b: Dict[str, Any],
    ) -> Tuple[bool, float, Dict[str, float]]:
        """Return (is_duplicate, combined_score, per_field_scores)."""
        scores: Dict[str, float] = {}

        title_a = job_a.get("title", "") or ""
        title_b = job_b.get("title", "") or ""
        scores["title"] = _title_similarity(title_a, title_b)

        company_a = job_a.get("company_name", "") or ""
        company_b = job_b.get("company_name", "") or ""
        scores["company"] = _company_similarity(company_a, company_b)

        desc_a = job_a.get("description", "") or ""
        desc_b = job_b.get("description", "") or ""
        scores["description"] = _description_similarity(desc_a, desc_b)

        loc_a = normalize_location(job_a.get("location"))
        loc_b = normalize_location(job_b.get("location"))
        scores["location"] = _similarity(loc_a, loc_b) if loc_a and loc_b else 0.5

        # Weighted combination
        weights = {"title": 0.40, "company": 0.30, "description": 0.20, "location": 0.10}
        combined = sum(scores[k] * weights[k] for k in weights)

        # Strong signal overrides: identical title + company is always duplicate
        if scores["title"] >= 0.95 and scores["company"] >= 0.90:
            return True, combined, scores

        is_dup = combined >= self.combined_threshold
        return is_dup, combined, scores

    def find_duplicates(
        self,
        existing_jobs: List[Dict[str, Any]],
        new_job: Dict[str, Any],
    ) -> List[Tuple[Dict[str, Any], float, Dict[str, float]]]:
        """Find all existing jobs that are duplicates of new_job."""
        matches = []
        for existing in existing_jobs:
            is_dup, score, field_scores = self.is_duplicate(existing, new_job)
            if is_dup:
                matches.append((existing, score, field_scores))
        return matches


def calculate_content_hash(job: Dict[str, Any]) -> str:
    """Calculate MD5 content hash for exact duplicate detection."""
    content = f"{job.get('title','')}|{job.get('company_name','')}|{job.get('location','')}|{job.get('description','')}"
    return hashlib.md5(content.encode()).hexdigest()


# ---------------------------------------------------------------------------
# Expired listing detection
# ---------------------------------------------------------------------------

def is_expired(
    job: Dict[str, Any],
    max_age_days: int = 30,
) -> bool:
    """Check if a job listing is likely expired based on posted date."""
    posted = job.get("posted_at")
    if not posted:
        return False  # Unknown date — don't assume expired
    if isinstance(posted, str):
        try:
            posted = datetime.fromisoformat(posted.replace("Z", "+00:00"))
        except Exception:
            return False
    age = (datetime.now(timezone.utc) - posted).days
    return age > max_age_days


def mark_expired_jobs(
    jobs: List[Dict[str, Any]],
    max_age_days: int = 30,
) -> List[str]:
    """Return IDs of jobs that are expired."""
    expired_ids = []
    for job in jobs:
        if is_expired(job, max_age_days):
            expired_ids.append(job.get("id"))
    return expired_ids
