import html
import re
from datetime import UTC, datetime

from worker.adapters.base import NormalizedJob, RawJob, SourceAdapter, fetch_with_retry

URL_RE = re.compile(r"https?://[^\s<>\"']+")


class HackerNewsAdapter(SourceAdapter):
    slug = "hackernews"
    supports_full_listing = False
    SEARCH_URL = "https://hn.algolia.com/api/v1/search?query=Ask%20HN%3A%20Who%20is%20hiring&tags=story&hitsPerPage=1"
    ITEM_URL = "https://hn.algolia.com/api/v1/items/{story_id}"

    async def fetch(self) -> list[RawJob]:
        search_resp = await fetch_with_retry(self.SEARCH_URL)
        hits = search_resp.json().get("hits", [])
        if not hits:
            return []
        story_id = hits[0].get("objectID")
        if not story_id:
            return []

        item_resp = await fetch_with_retry(self.ITEM_URL.format(story_id=story_id))
        children = item_resp.json().get("children", [])
        jobs: list[RawJob] = []
        for child in children:
            if not isinstance(child, dict) or not child.get("text"):
                continue
            jobs.append(RawJob(external_id=str(child["id"]), payload=child))
        return jobs

    def parse(self, raw: RawJob) -> NormalizedJob | None:
        p = raw.payload
        raw_text = (p.get("text") or "").strip()
        if not raw_text:
            return None

        plain_first_line = html.unescape(re.sub(r"<[^>]+>", " ", raw_text.split("<p>")[0])).strip()
        parts = [part.strip() for part in plain_first_line.split("|") if part.strip()]
        if len(parts) < 2:
            return None

        company = parts[0][:255]
        title = parts[1][:255]
        location = parts[2][:255] if len(parts) > 2 else "Remote"

        if "remote" not in plain_first_line.lower() and "remote" not in raw_text.lower():
            return None

        urls = URL_RE.findall(html.unescape(raw_text))
        hn_url = f"https://news.ycombinator.com/item?id={raw.external_id}"
        apply_url = urls[0] if urls else hn_url

        posted_at = None
        if p.get("created_at_i"):
            try:
                posted_at = datetime.fromtimestamp(int(p["created_at_i"]), tz=UTC)
            except (ValueError, TypeError):
                pass

        return NormalizedJob(
            external_id=raw.external_id,
            title=title,
            company_name=company,
            canonical_url=hn_url,
            apply_url=apply_url,
            description_html=raw_text,
            location_raw=location,
            remote_type="fully_remote",
            posted_at=posted_at,
            raw_payload=p,
        )
