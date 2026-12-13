from datetime import UTC, datetime

from worker.adapters.base import NormalizedJob, RawJob, SourceAdapter, fetch_with_retry


class ArbeitnowAdapter(SourceAdapter):
    slug = "arbeitnow"
    supports_full_listing = False
    API_URL = "https://www.arbeitnow.com/api/job-board-api"

    async def fetch(self) -> list[RawJob]:
        resp = await fetch_with_retry(self.API_URL)
        data = resp.json()
        jobs: list[RawJob] = []
        for item in data.get("data", []):
            if not isinstance(item, dict) or not item.get("remote"):
                continue
            slug = str(item.get("slug") or "")
            if slug:
                jobs.append(RawJob(external_id=slug, payload=item))
        return jobs

    def parse(self, raw: RawJob) -> NormalizedJob | None:
        p = raw.payload
        title = (p.get("title") or "").strip()
        company = (p.get("company_name") or "").strip()
        url = (p.get("url") or "").strip()
        if not title or not company or not url:
            return None

        posted_at = None
        if p.get("created_at"):
            try:
                posted_at = datetime.fromtimestamp(int(p["created_at"]), tz=UTC)
            except (ValueError, TypeError):
                pass

        return NormalizedJob(
            external_id=raw.external_id,
            title=title,
            company_name=company,
            canonical_url=url,
            apply_url=url,
            description_html=p.get("description") or "",
            location_raw=p.get("location") or "Remote",
            remote_type="fully_remote" if p.get("remote") else "unknown",
            tags=[str(t) for t in (p.get("tags") or []) if t],
            posted_at=posted_at,
            raw_payload=p,
        )
