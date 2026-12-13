from datetime import UTC, datetime

from worker.adapters.base import NormalizedJob, RawJob, SourceAdapter, fetch_with_retry


class RemotiveAdapter(SourceAdapter):
    slug = "remotive"
    supports_full_listing = True
    API_URL = "https://remotive.com/api/remote-jobs"

    async def fetch(self) -> list[RawJob]:
        resp = await fetch_with_retry(self.API_URL)
        data = resp.json()
        jobs: list[RawJob] = []
        for item in data.get("jobs", []):
            if not isinstance(item, dict) or "id" not in item:
                continue
            jobs.append(RawJob(external_id=str(item["id"]), payload=item))
        return jobs

    def parse(self, raw: RawJob) -> NormalizedJob | None:
        p = raw.payload
        title = (p.get("title") or "").strip()
        company = (p.get("company_name") or "").strip()
        url = (p.get("url") or "").strip()
        if not title or not company or not url:
            return None

        posted_at = None
        if p.get("publication_date"):
            try:
                posted_at = datetime.fromisoformat(str(p["publication_date"])).replace(tzinfo=UTC)
            except ValueError:
                pass

        return NormalizedJob(
            external_id=raw.external_id,
            title=title,
            company_name=company,
            canonical_url=url,
            apply_url=url,
            description_html=p.get("description") or "",
            location_raw=p.get("candidate_required_location") or "Worldwide",
            remote_type="fully_remote",
            employment_type=p.get("job_type"),
            tags=[str(t) for t in (p.get("tags") or []) if t],
            salary_text=p.get("salary") or None,
            posted_at=posted_at,
            raw_payload=p,
        )
