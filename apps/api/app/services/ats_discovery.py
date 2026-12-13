import json
import re
from dataclasses import dataclass
from typing import Any
from urllib.parse import urlparse

JSONLD_RE = re.compile(
    r'<script[^>]+type=["\']application/ld\+json["\'][^>]*>(.*?)</script>',
    re.IGNORECASE | re.DOTALL,
)


@dataclass
class DiscoveredATS:
    ats_type: str
    ats_token: str


def discover_ats_from_url(url: str) -> DiscoveredATS | None:
    """Detect ATS type and board token from a company careers/board URL."""
    parsed = urlparse(url)
    host = (parsed.hostname or "").lower()
    parts = [p for p in parsed.path.split("/") if p]
    if not parts:
        return None

    if "greenhouse.io" in host:
        return DiscoveredATS(ats_type="greenhouse", ats_token=parts[0])
    if "lever.co" in host:
        return DiscoveredATS(ats_type="lever", ats_token=parts[0])
    if "ashbyhq.com" in host:
        return DiscoveredATS(ats_type="ashby", ats_token=parts[0])
    if "workable.com" in host:
        return DiscoveredATS(ats_type="workable", ats_token=parts[0])
    if "smartrecruiters.com" in host:
        return DiscoveredATS(ats_type="smartrecruiters", ats_token=parts[0])
    return None


def extract_jobposting_jsonld(html_text: str) -> dict[str, Any] | None:
    """Extract schema.org JobPosting JSON-LD object from HTML."""
    for match in JSONLD_RE.finditer(html_text):
        raw = match.group(1).strip()
        try:
            data = json.loads(raw)
        except json.JSONDecodeError:
            continue

        candidates = data if isinstance(data, list) else [data]
        for item in candidates:
            if isinstance(item, dict) and item.get("@type") == "JobPosting":
                return item
    return None
