from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.job import Job, Source


async def test_application_snapshot_survives_expiry_and_csv_export(
    client: AsyncClient, db_session: AsyncSession
) -> None:
    src = Source(slug="remoteok", name="RemoteOK", type="api", enabled=True)
    db_session.add(src)
    await db_session.flush()

    job = Job(
        source_id=src.id,
        external_id="1",
        canonical_url="https://example.com/1",
        apply_url="https://example.com/1/apply",
        content_hash="h1",
        dedupe_key="d1",
        title="Backend Engineer",
        normalized_title="backend engineer",
        company_name="Acme",
        status="active",
    )
    db_session.add(job)
    await db_session.commit()

    login = await client.post(
        "/auth/login",
        json={"email": "admin@example.com", "password": "correct-password"},
    )
    assert login.status_code == 200

    create = await client.post(
        "/applications",
        json={"job_id": str(job.id), "status": "applied"},
    )
    assert create.status_code == 201
    app_id = create.json()["id"]
    assert create.json()["job_snapshot"]["title"] == "Backend Engineer"

    # Expire the underlying job
    job.status = "expired"
    await db_session.commit()

    create2 = await client.post(
        "/applications",
        json={"job_id": str(job.id), "status": "applied"},
    )
    assert create2.status_code == 201
    assert create2.json()["id"] == app_id

    lst = await client.get("/applications")
    assert lst.status_code == 200
    assert len(lst.json()) == 1
    assert lst.json()[0]["job_is_closed"] is True
    assert lst.json()[0]["title"] == "Backend Engineer"

    patch = await client.patch(f"/applications/{app_id}", json={"status": "interview"})
    assert patch.status_code == 200
    assert patch.json()["status"] == "interview"

    csv_resp = await client.get("/applications/export")
    assert csv_resp.status_code == 200
    assert "Backend Engineer" in csv_resp.text
