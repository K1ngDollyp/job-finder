from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.job import Job, Source


async def _login(client: AsyncClient) -> None:
    resp = await client.post(
        "/auth/login",
        json={"email": "admin@example.com", "password": "correct-password"},
    )
    assert resp.status_code == 200


async def test_jobs_requires_auth(client: AsyncClient) -> None:
    resp = await client.get("/jobs")
    assert resp.status_code == 401


async def test_list_and_get_jobs(client: AsyncClient, db_session: AsyncSession) -> None:
    src = Source(slug="remoteok", name="RemoteOK", type="api", enabled=True)
    db_session.add(src)
    await db_session.flush()

    j1 = Job(
        source_id=src.id,
        external_id="1",
        canonical_url="https://example.com/1",
        apply_url="https://example.com/1/apply",
        content_hash="h1",
        dedupe_key="d1",
        title="Senior Python Engineer",
        normalized_title="senior python engineer",
        company_name="Acme",
        description_html="<p>FastAPI and PostgreSQL</p>",
        remote_type="fully_remote",
        nigeria_eligibility="yes",
        salary_min=100000,
        salary_max=130000,
        salary_currency="USD",
        salary_period="year",
        salary_usd_annual_est=115000,
        fit_score=90,
        status="active",
    )
    j2 = Job(
        source_id=src.id,
        external_id="2",
        canonical_url="https://example.com/2",
        apply_url="https://example.com/2/apply",
        content_hash="h2",
        dedupe_key="d2",
        title="Expired Job",
        normalized_title="expired job",
        company_name="OldCo",
        status="expired",
    )
    db_session.add_all([j1, j2])
    await db_session.commit()

    await _login(client)

    list_resp = await client.get("/jobs?q=Python&nigeria_only=true")
    assert list_resp.status_code == 200
    data = list_resp.json()
    assert len(data["items"]) == 1
    assert data["items"][0]["title"] == "Senior Python Engineer"

    detail_resp = await client.get(f"/jobs/{j1.id}")
    assert detail_resp.status_code == 200
    detail = detail_resp.json()
    assert detail["description_html"] == "<p>FastAPI and PostgreSQL</p>"
    assert detail["apply_url"] == "https://example.com/1/apply"
