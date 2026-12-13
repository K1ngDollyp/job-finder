from datetime import UTC, datetime

from worker.adapters.base import NormalizedJob, RawJob, SourceAdapter, fetch_with_retry


class HimalayasAdapter(SourceAdapter):
    slug = "himalayas"
    supports_full_listing = False
    API_URL = "https://himalayas.app/jobs/api?limit=50"

    async def fetch(self) -> list[RawJob]:
        resp = await fetch_with_retry(self.API_URL)
        data = resp.json()
        return [
            RawJob(external_id=str(item["guid"]), payload=item)
            for item in data.get("jobs", [])
            if isinstance(item, dict) and item.get("guid")
        ]

    def parse(self, raw: RawJob) -> NormalizedJob | None:
        p = raw.payload
        title = (p.get("title") or "").strip()
        company = (p.get("companyName") or "").strip()
        url = (p.get("applicationLink") or p.get("guid") or "").strip()
        if not title or not company or not url:
            return None

        posted_at = None
        if p.get("pubDate"):
            try:
                posted_at = datetime.fromtimestamp(int(p["pubDate"]), tz=UTC)
            except (ValueError, TypeError):
                pass

        salary_text = None
        if p.get("minSalary") or p.get("maxSalary"):
            s_min = p.get("minSalary") or p.get("maxSalary")
            s_max = p.get("maxSalary") or p.get("minSalary")
            curr = p.get("currency") or "USD"
            salary_text = f"{s_min}-{s_max} {curr}/yr"

        locs = p.get("locationRestrictions") or []
        loc_raw = ", ".join(locs) if isinstance(locs, list) and locs else "Worldwide"

        return NormalizedJob(
            external_id=raw.external_id,
            title=title,
            company_name=company,
            canonical_url=url,
            apply_url=url,
            description_html=p.get("description") or "",
            location_raw=loc_raw,
            remote_type="fully_remote",
            tags=[str(c) for c in (p.get("categories") or []) if c],
            salary_text=salary_text,
            posted_at=posted_at,
            raw_payload=p,
        )
