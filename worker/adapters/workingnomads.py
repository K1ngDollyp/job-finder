from datetime import UTC, datetime

from worker.adapters.base import NormalizedJob, RawJob, SourceAdapter, fetch_with_retry


class WorkingNomadsAdapter(SourceAdapter):
    slug = "workingnomads"
    supports_full_listing = False
    API_URL = "https://www.workingnomads.com/api/exposed_jobs/"

    async def fetch(self) -> list[RawJob]:
        resp = await fetch_with_retry(self.API_URL)
        data = resp.json()
        return [
            RawJob(external_id=str(item["url"]), payload=item)
            for item in data[:50]
            if isinstance(item, dict) and item.get("url")
        ]

    def parse(self, raw: RawJob) -> NormalizedJob | None:
        p = raw.payload
        title = (p.get("title") or "").strip()
        company = (p.get("company_name") or "").strip()
        url = (p.get("url") or "").strip()
        if not title or not company or not url:
            return None

        posted_at = None
        if p.get("pub_date"):
            try:
                posted_at = datetime.fromisoformat(str(p["pub_date"]).replace("Z", "+00:00"))
            except ValueError:
                pass

        return NormalizedJob(
            external_id=raw.external_id,
            title=title,
            company_name=company,
            canonical_url=url,
            apply_url=url,
            description_html=p.get("description") or "",
            location_raw=p.get("location") or "Worldwide",
            remote_type="fully_remote",
            tags=[t.strip() for t in str(p.get("tags") or "").split(",") if t.strip()],
            posted_at=posted_at,
            raw_payload=p,
        )
