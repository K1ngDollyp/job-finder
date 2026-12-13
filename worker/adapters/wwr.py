import xml.etree.ElementTree as ET
from datetime import UTC, datetime
from email.utils import parsedate_to_datetime

from worker.adapters.base import NormalizedJob, RawJob, SourceAdapter, fetch_with_retry


class WeWorkRemotelyAdapter(SourceAdapter):
    slug = "weworkremotely"
    supports_full_listing = True
    RSS_URLS = [
        "https://weworkremotely.com/categories/remote-programming-jobs.rss",
        "https://weworkremotely.com/categories/remote-devops-sysadmin-jobs.rss",
    ]

    async def fetch(self) -> list[RawJob]:
        jobs: list[RawJob] = []
        seen_ids: set[str] = set()
        for url in self.RSS_URLS:
            resp = await fetch_with_retry(url)
            root = ET.fromstring(resp.text)
            for item in root.findall("./channel/item"):
                link = (item.findtext("link") or "").strip()
                guid = (item.findtext("guid") or link).strip()
                if not guid or guid in seen_ids:
                    continue
                seen_ids.add(guid)
                jobs.append(
                    RawJob(
                        external_id=guid,
                        payload={
                            "title": item.findtext("title") or "",
                            "link": link,
                            "description": item.findtext("description") or "",
                            "pubDate": item.findtext("pubDate") or "",
                            "region": item.findtext("region") or "",
                        },
                    )
                )
        return jobs

    def parse(self, raw: RawJob) -> NormalizedJob | None:
        p = raw.payload
        raw_title = (p.get("title") or "").strip()
        url = (p.get("link") or "").strip()
        if not raw_title or not url:
            return None

        # WWR titles are typically "Company: Job Title"
        if ":" in raw_title:
            company, title = [part.strip() for part in raw_title.split(":", 1)]
        else:
            company, title = "Unknown", raw_title

        if not title or not company:
            return None

        posted_at = None
        if p.get("pubDate"):
            try:
                posted_at = parsedate_to_datetime(p["pubDate"]).astimezone(UTC)
            except (TypeError, ValueError):
                pass

        return NormalizedJob(
            external_id=raw.external_id,
            title=title,
            company_name=company,
            canonical_url=url,
            apply_url=url,
            description_html=p.get("description") or "",
            location_raw=p.get("region") or "Worldwide",
            remote_type="fully_remote",
            posted_at=posted_at,
            raw_payload=p,
        )
