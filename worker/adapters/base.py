import os
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any

import httpx
from tenacity import retry, retry_if_exception_type, stop_after_attempt, wait_exponential

DEFAULT_USER_AGENT = os.getenv(
    "USER_AGENT", "RemoteJobAggregator/1.0 (+https://github.com/your-org/job-finder)"
)


@dataclass
class RawJob:
    external_id: str
    payload: dict[str, Any]


@dataclass
class NormalizedJob:
    external_id: str
    title: str
    company_name: str
    canonical_url: str
    apply_url: str
    description_html: str = ""
    location_raw: str | None = None
    remote_type: str = "fully_remote"
    employment_type: str | None = None
    tags: list[str] = field(default_factory=list)
    salary_text: str | None = None
    posted_at: datetime | None = None
    raw_payload: dict[str, Any] = field(default_factory=dict)


@dataclass
class LivenessResult:
    alive: bool | None  # True=open, False=closed, None=inconclusive (403/429/5xx)
    reason: str | None = None


@retry(
    stop=stop_after_attempt(3),
    wait=wait_exponential(multiplier=1, min=1, max=8),
    retry=retry_if_exception_type((httpx.TimeoutException, httpx.TransportError)),
    reraise=True,
)
async def fetch_with_retry(url: str, headers: dict[str, str] | None = None) -> httpx.Response:
    """Fetch URL with 15s timeout, identifiable User-Agent, and 3 retries."""
    merged_headers = {"User-Agent": DEFAULT_USER_AGENT}
    if headers:
        merged_headers.update(headers)
    async with httpx.AsyncClient(timeout=15.0, follow_redirects=True) as client:
        resp = await client.get(url, headers=merged_headers)
        resp.raise_for_status()
        return resp


class SourceAdapter(ABC):
    """Base interface for all job source adapters."""

    slug: str
    supports_full_listing: bool = False

    @abstractmethod
    async def fetch(self) -> list[RawJob]:
        """Fetch raw job records from the source."""

    @abstractmethod
    def parse(self, raw: RawJob) -> NormalizedJob | None:
        """Parse a raw job into NormalizedJob; return None if missing title/company/URL."""

    async def check_alive(self, canonical_url: str) -> LivenessResult:
        """Optional native liveness check."""
        return LivenessResult(alive=None, reason="not_implemented")
