import asyncio
import email
import imaplib
import os
import re
import sys
from datetime import UTC, datetime, timedelta
from pathlib import Path

API_DIR = Path(__file__).resolve().parent.parent / "apps" / "api"
if str(API_DIR) not in sys.path:
    sys.path.insert(0, str(API_DIR))

from sqlalchemy import select  # noqa: E402
from sqlalchemy.ext.asyncio import AsyncSession  # noqa: E402

from app.core.database import async_session_factory  # noqa: E402
from app.models.job import Job, JobEvent, JobTombstone, Source  # noqa: E402
from app.services.normalizer import compute_content_hash, compute_dedupe_key  # noqa: E402

JOB_LINK_RE = re.compile(
    r"https?://(?:www\.)?(?:linkedin\.com/jobs/view|indeed\.com/viewjob)[^\s\"'<>]+"
)


def extract_alert_links(raw_email_bytes: bytes) -> list[str]:
    """Extract job links from an alert email without scraping the target site."""
    msg = email.message_from_bytes(raw_email_bytes)
    links: list[str] = []
    for part in msg.walk():
        if part.get_content_type() in ("text/plain", "text/html"):
            payload = part.get_payload(decode=True)
            if isinstance(payload, bytes):
                text = payload.decode("utf-8", errors="ignore")
                links.extend(JOB_LINK_RE.findall(text))
    return list(dict.fromkeys(links))


def fetch_gmail_alert_links(label: str = "JobAlerts") -> list[str]:
    """Fetch unread alert emails from Gmail IMAP using an app password."""
    user = os.getenv("GMAIL_IMAP_USER", "")
    password = os.getenv("GMAIL_APP_PASSWORD", "")
    if not user or not password:
        return []

    links: list[str] = []
    with imaplib.IMAP4_SSL("imap.gmail.com") as imap:
        imap.login(user, password)
        imap.select(label)
        _, msg_nums = imap.search(None, "UNSEEN")
        for num in msg_nums[0].split():
            _, data = imap.fetch(num, "(RFC822)")
            for item in data:
                if isinstance(item, tuple):
                    links.extend(extract_alert_links(item[1]))
    return list(dict.fromkeys(links))


async def _ensure_alert_source(db: AsyncSession, slug: str, name: str) -> Source:
    src = (await db.execute(select(Source).where(Source.slug == slug))).scalar_one_or_none()
    if not src:
        src = Source(slug=slug, name=name, type="email", enabled=True, supports_full_listing=False)
        db.add(src)
        await db.flush()
    return src


async def ingest_alert_links(db: AsyncSession, links: list[str]) -> int:
    """Insert LinkedIn/Indeed alert links as unverified jobs with a 14-day TTL."""
    if not links:
        return 0
    now = datetime.now(UTC)
    inserted = 0

    li_src = await _ensure_alert_source(db, "linkedin-alert", "LinkedIn (Gmail Alert)")
    in_src = await _ensure_alert_source(db, "indeed-alert", "Indeed (Gmail Alert)")

    for url in links:
        is_li = "linkedin.com" in url.lower()
        src = li_src if is_li else in_src
        ext_id = url[:255]

        tomb = (
            await db.execute(
                select(JobTombstone).where(
                    JobTombstone.source_id == src.id, JobTombstone.external_id == ext_id
                )
            )
        ).scalar_one_or_none()
        if tomb:
            continue

        existing = (
            await db.execute(
                select(Job).where(Job.source_id == src.id, Job.external_id == ext_id)
            )
        ).scalar_one_or_none()
        if existing:
            continue

        title = "LinkedIn Job Alert" if is_li else "Indeed Job Alert"
        company = "LinkedIn" if is_li else "Indeed"
        job = Job(
            source_id=src.id,
            external_id=ext_id,
            canonical_url=url[:1024],
            apply_url=url[:1024],
            content_hash=compute_content_hash(title, company, "", url),
            dedupe_key=compute_dedupe_key(company, title, "Remote"),
            title=title,
            normalized_title=title.lower(),
            company_name=company,
            description_html="<p>Imported from Gmail job alert. Open link to view full details.</p>",
            remote_type="unknown",
            verification_state="unverified",
            valid_through=now + timedelta(days=14),
            first_seen_at=now,
            last_seen_at=now,
            status="active",
        )
        db.add(job)
        await db.flush()
        db.add(JobEvent(job_id=job.id, event_type="discovered", at=now))
        inserted += 1

    await db.commit()
    return inserted


async def main() -> None:
    links = fetch_gmail_alert_links()
    async with async_session_factory() as db:
        inserted = await ingest_alert_links(db, links)
        print(f"Gmail alerts: found={len(links)} inserted={inserted}")


if __name__ == "__main__":
    asyncio.run(main())
