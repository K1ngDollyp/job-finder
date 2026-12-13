import sys
from pathlib import Path
from unittest.mock import AsyncMock, patch

from sqlalchemy.ext.asyncio import AsyncSession

ROOT_DIR = Path(__file__).resolve().parents[3]
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from worker.digest import build_and_send_digest  # noqa: E402
from worker.gmail_alerts import extract_alert_links  # noqa: E402

from app.models.job import Job, Source  # noqa: E402
from app.services.liveness import LivenessCheckResult  # noqa: E402


async def test_digest_excludes_expired_jobs(db_session: AsyncSession) -> None:
    src = Source(slug="remoteok", name="RemoteOK", type="api", enabled=True)
    db_session.add(src)
    await db_session.flush()

    j_open = Job(
        source_id=src.id,
        external_id="open-1",
        canonical_url="https://example.com/open",
        apply_url="https://example.com/open",
        content_hash="h1",
        dedupe_key="d1",
        title="Open Role",
        normalized_title="open role",
        company_name="Acme",
        fit_score=95,
        status="active",
    )
    j_dead = Job(
        source_id=src.id,
        external_id="dead-1",
        canonical_url="https://example.com/dead",
        apply_url="https://example.com/dead",
        content_hash="h2",
        dedupe_key="d2",
        title="Dead Role",
        normalized_title="dead role",
        company_name="Acme",
        fit_score=99,
        status="active",
    )
    db_session.add_all([j_open, j_dead])
    await db_session.commit()

    async def fake_check(url: str) -> LivenessCheckResult:
        if "dead" in url:
            return LivenessCheckResult(alive=False, reason="http_404", status_code=404)
        return LivenessCheckResult(alive=True, reason="http_ok", status_code=200)

    with (
        patch("worker.digest.check_url_liveness", side_effect=fake_check),
        patch("worker.digest.send_telegram_message", new=AsyncMock(return_value=True)) as mock_tg,
    ):
        sent = await build_and_send_digest(db_session, top_n=5)

    assert len(sent) == 1
    assert sent[0].title == "Open Role"
    assert mock_tg.await_count == 1


def test_gmail_alert_link_extraction() -> None:
    raw = (
        b"Subject: Job Alert\r\nContent-Type: text/plain\r\n\r\n"
        b"Check out https://www.linkedin.com/jobs/view/123456 and https://indeed.com/viewjob?jk=abc"
    )
    links = extract_alert_links(raw)
    assert len(links) == 2
