from datetime import UTC, datetime

from worker.adapters.base import NormalizedJob, RawJob, SourceAdapter, fetch_with_retry


class RemoteOKAdapter(SourceAdapter):
    slug = "remoteok"
    supports_full_listing = True
    API_URL = "https://remoteok.com/api"

    async def fetch(self) -> list[RawJob]:
        resp = await fetch_with_retry(self.API_URL)
        data = resp.json()
        jobs: list[RawJob] = []
        for item in data:
            if not isinstance(item, dict) or "id" not in item or "position" not in item:
                continue
            jobs.append(RawJob(external_id=str(item["id"]), payload=item))
        return jobs

    def parse(self, raw: RawJob) -> NormalizedJob | None:
        p = raw.payload
        title = (p.get("position") or "").strip()
        company = (p.get("company") or "").strip()
        url = (p.get("url") or "").strip()
        if not title or not company or not url:
            return None

        posted_at = None
        if p.get("epoch"):
            try:
                posted_at = datetime.fromtimestamp(int(p["epoch"]), tz=UTC)
            except (ValueError, TypeError):
                pass

        salary_text = None
        if p.get("salary_min") or p.get("salary_max"):
            s_min = p.get("salary_min") or p.get("salary_max")
            s_max = p.get("salary_max") or p.get("salary_min")
            salary_text = f"${s_min}-${s_max}/yr"

        return NormalizedJob(
            external_id=raw.external_id,
            title=title,
            company_name=company,
            canonical_url=url,
            apply_url=(p.get("apply_url") or url).strip(),
            description_html=p.get("description") or "",
            location_raw=p.get("location") or "Worldwide",
            remote_type="fully_remote",
            tags=[str(t) for t in (p.get("tags") or []) if t],
            salary_text=salary_text,
            posted_at=posted_at,
            raw_payload=p,
        )
