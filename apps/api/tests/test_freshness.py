import sys
from datetime import UTC, datetime, timedelta
from pathlib import Path
from unittest.mock import patch

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

ROOT_DIR = Path(__file__).resolve().parents[3]
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from worker.adapters.base import NormalizedJob, RawJob, SourceAdapter  # noqa: E402
from worker.ingest import ingest_source  # noqa: E402
from worker.liveness import run_liveness_batch  # noqa: E402

from app.models.job import Job, Source  # noqa: E402
from app.services.liveness import LivenessCheckResult, is_safe_public_url  # noqa: E402


def test_ssrf_blocks_private_and_loopback() -> None:
    assert is_safe_public_url("http://127.0.0.1/secret") is False
    assert is_safe_public_url("http://169.254.169.254/latest/meta-data/") is False
    assert is_safe_public_url("file:///etc/passwd") is False


class ShrinkableAdapter(SourceAdapter):
    slug = "shrinkable"
    supports_full_listing = True

    def __init__(self, count: int) -> None:
        self.count = count

    async def fetch(self) -> list[RawJob]:
        return [
            RawJob(
                external_id=f"j-{i}",
                payload={"title": f"Role {i}", "company": "Acme", "url": f"https://example.com/{i}"},
            )
            for i in range(self.count)
        ]

    def parse(self, raw: RawJob) -> NormalizedJob | None:
        p = raw.payload
        return NormalizedJob(
            external_id=raw.external_id,
            title=p["title"],
            company_name=p["company"],
            canonical_url=p["url"],
            apply_url=p["url"],
        )


async def test_circuit_breaker_and_layer1_expiry(db_session: AsyncSession) -> None:
    # Run 1: 10 jobs
    r1 = await ingest_source(db_session, ShrinkableAdapter(10))
    assert r1.status == "success"
    assert r1.new == 10

    # Circuit breaker: 2 jobs (< 50% of 10) -> aborted_by_guard, nothing expires
    r2 = await ingest_source(db_session, ShrinkableAdapter(2))
    assert r2.status == "aborted_by_guard"
    assert r2.expired == 0

    # Layer 1: 8 jobs (>= 50%), 2 missing -> missed_runs=1 (still active), then 2nd run -> expired
    r3 = await ingest_source(db_session, ShrinkableAdapter(8))
    assert r3.status == "success"
    assert r3.expired == 0

    r4 = await ingest_source(db_session, ShrinkableAdapter(8))
    assert r4.status == "success"
    assert r4.expired == 2


async def test_layer2_and_layer3_liveness(db_session: AsyncSession) -> None:
    src = Source(slug="test-src", name="Test", type="api", enabled=True)
    db_session.add(src)
    await db_session.flush()

    now = datetime.now(UTC)
    j_dead = Job(
        source_id=src.id,
        external_id="dead",
        canonical_url="https://example.com/dead",
        apply_url="https://example.com/dead",
        content_hash="h1",
        dedupe_key="d1",
        title="Dead Job",
        normalized_title="dead job",
        company_name="Acme",
        status="active",
        last_seen_at=now,
    )
    j_403 = Job(
        source_id=src.id,
        external_id="403",
        canonical_url="https://example.com/403",
        apply_url="https://example.com/403",
        content_hash="h2",
        dedupe_key="d2",
        title="Blocked Job",
        normalized_title="blocked job",
        company_name="Acme",
        status="active",
        last_seen_at=now,
    )
    j_stale = Job(
        source_id=src.id,
        external_id="stale",
        canonical_url="https://example.com/stale",
        apply_url="https://example.com/stale",
        content_hash="h3",
        dedupe_key="d3",
        title="Old Job",
        normalized_title="old job",
        company_name="Acme",
        status="active",
        last_seen_at=now - timedelta(days=25),
    )
    db_session.add_all([j_dead, j_403, j_stale])
    await db_session.commit()

    async def fake_check(url: str) -> LivenessCheckResult:
        if "dead" in url:
            return LivenessCheckResult(alive=False, reason="http_404", status_code=404)
        if "403" in url:
            return LivenessCheckResult(alive=None, reason="http_403", status_code=403)
        return LivenessCheckResult(alive=None, reason="timeout_or_network_error")

    with patch("worker.liveness.check_url_liveness", side_effect=fake_check):
        stats = await run_liveness_batch(db_session, batch_size=10)

    assert stats["expired"] == 1
    assert stats["unverified"] == 2
    assert stats["stale"] == 1

    dead_row = (await db_session.execute(select(Job).where(Job.id == j_dead.id))).scalar_one()
    assert dead_row.status == "expired"

    blocked_row = (await db_session.execute(select(Job).where(Job.id == j_403.id))).scalar_one()
    assert blocked_row.status == "active"
    assert blocked_row.verification_state == "unverified"

    stale_row = (await db_session.execute(select(Job).where(Job.id == j_stale.id))).scalar_one()
    assert stale_row.status == "stale"


async def test_circuit_breaker_5_of_100(db_session: AsyncSession) -> None:
    r1 = await ingest_source(db_session, ShrinkableAdapter(100))
    assert r1.status == "success"
    assert r1.new == 100

    r2 = await ingest_source(db_session, ShrinkableAdapter(5))
    assert r2.status == "aborted_by_guard"
    assert r2.expired == 0


async def test_unverifiable_source_stays_unverified_and_14d_ttl(db_session: AsyncSession) -> None:
    hn = Source(slug="hackernews", name="Hacker News", type="api", enabled=True)
    db_session.add(hn)
    await db_session.flush()

    now = datetime.now(UTC)
    j_recent = Job(
        source_id=hn.id,
        external_id="hn-1",
        canonical_url="https://news.ycombinator.com/item?id=1",
        apply_url="https://news.ycombinator.com/item?id=1",
        content_hash="h1",
        dedupe_key="d1",
        title="HN Role",
        normalized_title="hn role",
        company_name="Acme",
        status="active",
        last_seen_at=now - timedelta(days=2),
    )
    j_old = Job(
        source_id=hn.id,
        external_id="hn-2",
        canonical_url="https://news.ycombinator.com/item?id=2",
        apply_url="https://news.ycombinator.com/item?id=2",
        content_hash="h2",
        dedupe_key="d2",
        title="Old HN Role",
        normalized_title="old hn role",
        company_name="Acme",
        status="active",
        last_seen_at=now - timedelta(days=15),
    )
    db_session.add_all([j_recent, j_old])
    await db_session.commit()

    stats = await run_liveness_batch(db_session, batch_size=10)
    assert stats["unverified"] == 1
    assert stats["expired"] == 1
    assert stats["verified"] == 0
