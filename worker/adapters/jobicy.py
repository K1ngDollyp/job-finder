from datetime import UTC, datetime

from worker.adapters.base import NormalizedJob, RawJob, SourceAdapter, fetch_with_retry


class JobicyAdapter(SourceAdapter):
    slug = "jobicy"
    supports_full_listing = False
    API_URL = "https://jobicy.com/api/v2/remote-jobs?count=50"

    async def fetch(self) -> list[RawJob]:
        resp = await fetch_with_retry(self.API_URL)
        data = resp.json()
        return [
            RawJob(external_id=str(item["id"]), payload=item)
            for item in data.get("jobs", [])
            if isinstance(item, dict) and "id" in item
        ]

    def parse(self, raw: RawJob) -> NormalizedJob | None:
        p = raw.payload
        title = (p.get("jobTitle") or "").strip()
        company = (p.get("companyName") or "").strip()
        url = (p.get("url") or "").strip()
        if not title or not company or not url:
            return None

        posted_at = None
        if p.get("pubDate"):
            try:
                posted_at = datetime.fromisoformat(str(p["pubDate"]).replace("Z", "+00:00"))
            except ValueError:
                pass

        salary_text = None
        if p.get("annualSalaryMin") or p.get("annualSalaryMax"):
            s_min = p.get("annualSalaryMin") or p.get("annualSalaryMax")
            s_max = p.get("annualSalaryMax") or p.get("annualSalaryMin")
            curr = p.get("salaryCurrency") or "USD"
            salary_text = f"{s_min}-{s_max} {curr}/yr"

        raw_emp = p.get("jobType")
        emp_type = str(raw_emp[0]) if isinstance(raw_emp, list) and raw_emp else (str(raw_emp) if raw_emp else None)

        return NormalizedJob(
            external_id=raw.external_id,
            title=title,
            company_name=company,
            canonical_url=url,
            apply_url=url,
            description_html=p.get("jobDescription") or "",
            location_raw=p.get("jobGeo") or "Worldwide",
            remote_type="fully_remote",
            employment_type=emp_type[:32] if emp_type else None,
            salary_text=salary_text,
            posted_at=posted_at,
            raw_payload=p,
        )
