import sys
from pathlib import Path

from httpx import AsyncClient

ROOT_DIR = Path(__file__).resolve().parents[3]
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from worker.adapters.ats import (  # noqa: E402
    AshbyAdapter,
    GreenhouseAdapter,
    LeverAdapter,
    SmartRecruitersAdapter,
    WorkableAdapter,
)
from worker.adapters.base import RawJob  # noqa: E402

from app.services.ats_discovery import discover_ats_from_url, extract_jobposting_jsonld  # noqa: E402


def test_ats_adapters_parse() -> None:
    gh = GreenhouseAdapter("stripe", "Stripe").parse(
        RawJob(
            external_id="stripe:1",
            payload={
                "id": 1,
                "title": "Backend Engineer",
                "absolute_url": "https://boards.greenhouse.io/stripe/jobs/1",
                "location": {"name": "Remote"},
            },
        )
    )
    assert gh is not None and gh.remote_type == "fully_remote"

    lv = LeverAdapter("netflix", "Netflix").parse(
        RawJob(
            external_id="netflix:2",
            payload={
                "id": "2",
                "text": "Staff Engineer",
                "hostedUrl": "https://jobs.lever.co/netflix/2",
                "categories": {"location": "Remote"},
            },
        )
    )
    assert lv is not None and lv.title == "Staff Engineer"

    ash = AshbyAdapter("linear", "Linear").parse(
        RawJob(
            external_id="linear:3",
            payload={
                "id": "3",
                "title": "Product Engineer",
                "jobUrl": "https://jobs.ashbyhq.com/linear/3",
                "isRemote": True,
            },
        )
    )
    assert ash is not None and ash.remote_type == "fully_remote"

    wk = WorkableAdapter("acme", "Acme").parse(
        RawJob(
            external_id="acme:4",
            payload={
                "shortcode": "4",
                "title": "QA Engineer",
                "url": "https://apply.workable.com/acme/j/4",
                "telecommuting": True,
            },
        )
    )
    assert wk is not None and wk.remote_type == "fully_remote"

    sr = SmartRecruitersAdapter("visa", "Visa").parse(
        RawJob(
            external_id="visa:5",
            payload={
                "id": "5",
                "name": "Security Engineer",
                "ref": "https://jobs.smartrecruiters.com/visa/5",
                "location": {"remote": True, "city": "Remote"},
            },
        )
    )
    assert sr is not None and sr.remote_type == "fully_remote"


def test_ats_discovery_and_jsonld() -> None:
    d = discover_ats_from_url("https://boards.greenhouse.io/stripe")
    assert d is not None and d.ats_type == "greenhouse" and d.ats_token == "stripe"

    html = '<script type="application/ld+json">{"@type": "JobPosting", "title": "SRE"}</script>'
    ld = extract_jobposting_jsonld(html)
    assert ld is not None and ld["title"] == "SRE"


async def test_companies_api_crud_and_block(client: AsyncClient) -> None:
    login = await client.post(
        "/auth/login",
        json={"email": "admin@example.com", "password": "correct-password"},
    )
    assert login.status_code == 200

    create = await client.post(
        "/companies",
        json={"name": "Stripe", "ats_type": "greenhouse", "ats_token": "stripe"},
    )
    assert create.status_code == 201
    cid = create.json()["id"]

    block = await client.post(f"/companies/{cid}/block")
    assert block.status_code == 200
    assert block.json()["is_blocked"] is True
