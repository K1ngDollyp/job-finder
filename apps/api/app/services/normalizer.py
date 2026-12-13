import hashlib
import re

NON_ALNUM_RE = re.compile(r"[^a-z0-9]+")


def normalize_text(value: str) -> str:
    """Lowercase and collapse non-alphanumeric characters."""
    return NON_ALNUM_RE.sub(" ", value.lower()).strip()


def normalize_company(name: str) -> str:
    """Normalize company name for dedupe and matching."""
    cleaned = normalize_text(name)
    for suffix in (" inc", " llc", " ltd", " corp", " gmbh", " limited"):
        if cleaned.endswith(suffix):
            cleaned = cleaned[: -len(suffix)].strip()
    return cleaned


def location_bucket(location: str | None) -> str:
    """Map raw location to a coarse bucket for dedupe_key."""
    if not location:
        return "global"
    loc = location.lower()
    if any(k in loc for k in ("worldwide", "anywhere", "global", "remote")):
        return "global"
    if any(k in loc for k in ("us", "usa", "united states", "north america")):
        return "us"
    if any(k in loc for k in ("eu", "europe", "emea", "uk", "united kingdom")):
        return "emea"
    return normalize_text(location)[:32] or "global"


def compute_dedupe_key(company: str, title: str, location: str | None) -> str:
    """Compute SHA-256 dedupe_key from normalized company, title, and location bucket."""
    raw = f"{normalize_company(company)}|{normalize_text(title)}|{location_bucket(location)}"
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()


def compute_content_hash(title: str, company: str, description_html: str, apply_url: str) -> str:
    """Compute SHA-256 content_hash to detect meaningful job updates."""
    raw = f"{title}|{company}|{description_html}|{apply_url}"
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()
