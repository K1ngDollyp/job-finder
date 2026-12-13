from datetime import UTC, datetime

from worker.adapters.base import (
    LivenessResult,
    NormalizedJob,
    RawJob,
    SourceAdapter,
    fetch_with_retry,
)


class GreenhouseAdapter(SourceAdapter):
    slug = "greenhouse"
    supports_full_listing = True

    def __init__(self, token: str, company_name: str | None = None) -> None:
        self.token = token
        self.company_name = company_name or token

    async def fetch(self) -> list[RawJob]:
        url = f"https://boards-api.greenhouse.io/v1/boards/{self.token}/jobs?content=true"
        resp = await fetch_with_retry(url)
        data = resp.json()
        return [
            RawJob(external_id=f"{self.token}:{item['id']}", payload=item)
            for item in data.get("jobs", [])
            if isinstance(item, dict) and "id" in item
        ]

    def parse(self, raw: RawJob) -> NormalizedJob | None:
        p = raw.payload
        title = (p.get("title") or "").strip()
        url = (p.get("absolute_url") or "").strip()
        if not title or not url:
            return None
        loc = (p.get("location") or {}).get("name")
        return NormalizedJob(
            external_id=raw.external_id,
            title=title,
            company_name=self.company_name,
            canonical_url=url,
            apply_url=url,
            description_html=p.get("content") or "",
            location_raw=loc,
            remote_type="fully_remote" if loc and "remote" in loc.lower() else "unknown",
            raw_payload=p,
        )

    async def check_alive(self, canonical_url: str) -> LivenessResult:
        try:
            await fetch_with_retry(canonical_url)
            return LivenessResult(alive=True, reason="greenhouse_ok")
        except Exception as exc:
            if "404" in str(exc):
                return LivenessResult(alive=False, reason="greenhouse_404")
            return LivenessResult(alive=None, reason="greenhouse_inconclusive")


class LeverAdapter(SourceAdapter):
    slug = "lever"
    supports_full_listing = True

    def __init__(self, token: str, company_name: str | None = None) -> None:
        self.token = token
        self.company_name = company_name or token

    async def fetch(self) -> list[RawJob]:
        url = f"https://api.lever.co/v0/postings/{self.token}?mode=json"
        resp = await fetch_with_retry(url)
        data = resp.json()
        return [
            RawJob(external_id=f"{self.token}:{item['id']}", payload=item)
            for item in data
            if isinstance(item, dict) and "id" in item
        ]

    def parse(self, raw: RawJob) -> NormalizedJob | None:
        p = raw.payload
        title = (p.get("text") or "").strip()
        url = (p.get("hostedUrl") or "").strip()
        if not title or not url:
            return None
        cats = p.get("categories") or {}
        loc = cats.get("location")
        posted_at = None
        if p.get("createdAt"):
            try:
                posted_at = datetime.fromtimestamp(int(p["createdAt"]) / 1000, tz=UTC)
            except (ValueError, TypeError):
                pass
        return NormalizedJob(
            external_id=raw.external_id,
            title=title,
            company_name=self.company_name,
            canonical_url=url,
            apply_url=(p.get("applyUrl") or url).strip(),
            description_html=p.get("description") or "",
            location_raw=loc,
            remote_type="fully_remote" if loc and "remote" in loc.lower() else "unknown",
            employment_type=cats.get("commitment"),
            posted_at=posted_at,
            raw_payload=p,
        )


class AshbyAdapter(SourceAdapter):
    slug = "ashby"
    supports_full_listing = True

    def __init__(self, token: str, company_name: str | None = None) -> None:
        self.token = token
        self.company_name = company_name or token

    async def fetch(self) -> list[RawJob]:
        url = f"https://api.ashbyhq.com/posting-api/job-board/{self.token}"
        resp = await fetch_with_retry(url)
        data = resp.json()
        return [
            RawJob(external_id=f"{self.token}:{item['id']}", payload=item)
            for item in data.get("jobs", [])
            if isinstance(item, dict) and "id" in item
        ]

    def parse(self, raw: RawJob) -> NormalizedJob | None:
        p = raw.payload
        title = (p.get("title") or "").strip()
        url = (p.get("jobUrl") or "").strip()
        if not title or not url:
            return None
        loc = p.get("location")
        return NormalizedJob(
            external_id=raw.external_id,
            title=title,
            company_name=self.company_name,
            canonical_url=url,
            apply_url=(p.get("applyUrl") or url).strip(),
            description_html=p.get("descriptionHtml") or p.get("descriptionPlain") or "",
            location_raw=loc,
            remote_type="fully_remote" if p.get("isRemote") else "unknown",
            raw_payload=p,
        )


class WorkableAdapter(SourceAdapter):
    slug = "workable"
    supports_full_listing = True

    def __init__(self, token: str, company_name: str | None = None) -> None:
        self.token = token
        self.company_name = company_name or token

    async def fetch(self) -> list[RawJob]:
        url = f"https://apply.workable.com/api/v1/widget/accounts/{self.token}"
        resp = await fetch_with_retry(url)
        data = resp.json()
        return [
            RawJob(external_id=f"{self.token}:{item['shortcode']}", payload=item)
            for item in data.get("jobs", [])
            if isinstance(item, dict) and "shortcode" in item
        ]

    def parse(self, raw: RawJob) -> NormalizedJob | None:
        p = raw.payload
        title = (p.get("title") or "").strip()
        url = (p.get("url") or "").strip()
        if not title or not url:
            return None
        return NormalizedJob(
            external_id=raw.external_id,
            title=title,
            company_name=self.company_name,
            canonical_url=url,
            apply_url=url,
            description_html="",
            location_raw=p.get("city") or p.get("country"),
            remote_type="fully_remote" if p.get("telecommuting") else "unknown",
            raw_payload=p,
        )


class SmartRecruitersAdapter(SourceAdapter):
    slug = "smartrecruiters"
    supports_full_listing = True

    def __init__(self, token: str, company_name: str | None = None) -> None:
        self.token = token
        self.company_name = company_name or token

    async def fetch(self) -> list[RawJob]:
        url = f"https://api.smartrecruiters.com/v1/companies/{self.token}/postings"
        resp = await fetch_with_retry(url)
        data = resp.json()
        return [
            RawJob(external_id=f"{self.token}:{item['id']}", payload=item)
            for item in data.get("content", [])
            if isinstance(item, dict) and "id" in item
        ]

    def parse(self, raw: RawJob) -> NormalizedJob | None:
        p = raw.payload
        title = (p.get("name") or "").strip()
        ref = (p.get("ref") or "").strip()
        if not title or not ref:
            return None
        loc = (p.get("location") or {}).get("city")
        return NormalizedJob(
            external_id=raw.external_id,
            title=title,
            company_name=self.company_name,
            canonical_url=ref,
            apply_url=ref,
            description_html="",
            location_raw=loc,
            remote_type="fully_remote" if (p.get("location") or {}).get("remote") else "unknown",
            raw_payload=p,
        )
