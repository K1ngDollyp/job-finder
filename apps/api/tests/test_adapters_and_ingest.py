import sys
from pathlib import Path

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

ROOT_DIR = Path(__file__).resolve().parents[3]
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from worker.adapters.arbeitnow import ArbeitnowAdapter  # noqa: E402
from worker.adapters.base import RawJob, SourceAdapter  # noqa: E402
from worker.adapters.himalayas import HimalayasAdapter  # noqa: E402
from worker.adapters.hn import HackerNewsAdapter  # noqa: E402
from worker.adapters.jobicy import JobicyAdapter  # noqa: E402
from worker.adapters.remoteok import RemoteOKAdapter  # noqa: E402
from worker.adapters.remotive import RemotiveAdapter  # noqa: E402
from worker.adapters.workingnomads import WorkingNomadsAdapter  # noqa: E402
from worker.adapters.wwr import WeWorkRemotelyAdapter  # noqa: E402
from worker.ingest import ingest_source  # noqa: E402

from app.models.job import Job  # noqa: E402


def test_all_five_adapters_parse_fixtures() -> None:
    rok = RemoteOKAdapter().parse(
        RawJob(
            external_id="101",
            payload={
                "id": 101,
                "position": "Python Engineer",
                "company": "Acme",
                "url": "https://remoteok.com/101",
                "salary_min": 100000,
                "salary_max": 120000,
            },
        )
    )
    assert rok is not None and rok.title == "Python Engineer"

    rem = RemotiveAdapter().parse(
        RawJob(
            external_id="202",
            payload={
                "id": 202,
                "title": "Go Developer",
                "company_name": "Beta",
                "url": "https://remotive.com/202",
            },
        )
    )
    assert rem is not None and rem.company_name == "Beta"

    wwr = WeWorkRemotelyAdapter().parse(
        RawJob(
            external_id="303",
            payload={
                "title": "Gamma: Staff SRE",
                "link": "https://weworkremotely.com/303",
            },
        )
    )
    assert wwr is not None and wwr.company_name == "Gamma" and wwr.title == "Staff SRE"

    arb = ArbeitnowAdapter().parse(
        RawJob(
            external_id="404",
            payload={
                "slug": "404",
                "title": "Frontend Eng",
                "company_name": "Delta",
                "url": "https://arbeitnow.com/404",
                "remote": True,
            },
        )
    )
    assert arb is not None and arb.remote_type == "fully_remote"

    hn = HackerNewsAdapter().parse(
        RawJob(
            external_id="505",
            payload={
                "id": 505,
                "text": "Epsilon | Backend Engineer | Remote (Worldwide) | https://epsilon.dev/jobs",
            },
        )
    )
    assert hn is not None and hn.company_name == "Epsilon"

    him = HimalayasAdapter().parse(
        RawJob(
            external_id="him-1",
            payload={
                "guid": "him-1",
                "title": "Staff Backend Engineer",
                "companyName": "Zeta",
                "applicationLink": "https://himalayas.app/jobs/1",
            },
        )
    )
    assert him is not None and him.company_name == "Zeta"

    jobicy = JobicyAdapter().parse(
        RawJob(
            external_id="jbc-1",
            payload={
                "id": 1,
                "jobTitle": "Full Stack Engineer",
                "companyName": "Eta",
                "url": "https://jobicy.com/jobs/1",
            },
        )
    )
    assert jobicy is not None and jobicy.title == "Full Stack Engineer"

    wn = WorkingNomadsAdapter().parse(
        RawJob(
            external_id="https://workingnomads.com/jobs/1",
            payload={
                "title": "DevOps Engineer",
                "company_name": "Theta",
                "url": "https://workingnomads.com/jobs/1",
            },
        )
    )
    assert wn is not None and wn.company_name == "Theta"


class FakeAdapter(SourceAdapter):
    slug = "fake-source"
    supports_full_listing = True

    async def fetch(self) -> list[RawJob]:
        return [
            RawJob(
                external_id="job-1",
                payload={
                    "title": "Senior Python Engineer",
                    "company": "Acme",
                    "url": "https://example.com/job-1",
                    "description": "<p>Build APIs</p><script>bad()</script>",
                },
            )
        ]

    def parse(self, raw: RawJob):  # type: ignore[override]
        from worker.adapters.base import NormalizedJob

        p = raw.payload
        return NormalizedJob(
            external_id=raw.external_id,
            title=p["title"],
            company_name=p["company"],
            canonical_url=p["url"],
            apply_url=p["url"],
            description_html=p["description"],
        )


async def test_ingest_idempotent_no_duplicates(db_session: AsyncSession) -> None:
    adapter = FakeAdapter()
    run1 = await ingest_source(db_session, adapter)
    assert run1.status == "success"
    assert run1.new == 1

    run2 = await ingest_source(db_session, adapter)
    assert run2.status == "success"
    assert run2.new == 0
    assert run2.updated == 0

    count = await db_session.scalar(select(func.count(Job.id)))
    assert count == 1
