from datetime import UTC, datetime

import pytest

from app.services.enrichment import detect_nigeria_eligibility, enrich_job
from app.services.scoring import score_fit, score_scam


@pytest.mark.parametrize(
    ("location", "description", "expected"),
    [
        ("REMOTE or HQ", "Join Noom health coaching.", "unknown"),
        ("Remote job", "Makersite GmbH engineering team.", "unknown"),
        ("Remote", "Great engineering team.", "unknown"),
        ("Hybrid", "Office in Berlin.", "unknown"),
        ("", "We are a fast-growing startup.", "unknown"),
        ("Remote", "Global team of builders.", "unknown"),
        ("Remote", "We serve global customers.", "unknown"),
        ("Worldwide", "We hire globally.", "yes"),
        ("Anywhere", "Work from anywhere.", "yes"),
        ("Nigeria", "Remote in Lagos, Nigeria.", "yes"),
        ("Africa", "Hiring across Africa.", "yes"),
        ("Remote", "Open to any country.", "yes"),
        ("Global Remote", "Distributed team.", "yes"),
        ("Remote Global", "Engineering role.", "yes"),
        ("Remote", "Work from anywhere in the world.", "yes"),
        ("EMEA", "European and African timezones.", "likely"),
        ("Remote", "Must overlap with UTC+1.", "likely"),
        ("Remote", "GMT+1 timezone overlap.", "likely"),
        ("Remote", "CET business hours.", "likely"),
        ("Remote", "European timezone overlap.", "likely"),
        ("US Only", "Remote within the US.", "no"),
        ("USA Only", "Remote role.", "no"),
        ("United States Only", "Benefits included.", "no"),
        ("UK Only", "London or remote UK.", "no"),
        ("EU Only", "Must be in EU.", "no"),
        ("Canada Only", "Remote Canada.", "no"),
        ("Europe Only", "Remote Europe.", "no"),
        ("North America Only", "Remote.", "no"),
        ("Remote", "Must be authorized to work in the US.", "no"),
        ("Remote", "Must be authorized to work in the UK.", "no"),
        ("Remote", "Must reside in Germany.", "no"),
        ("Remote", "Must reside in Canada.", "no"),
        ("Remote", "No visa sponsorship available.", "no"),
        ("Remote - US", "US only for this role.", "no"),
        ("Worldwide", "Remote - Worldwide.", "yes"),
        ("Lagos, Nigeria", "Remote friendly.", "yes"),
        ("Remote (Anywhere)", "Async team.", "yes"),
        ("Remote", "Remote-first.", "unknown"),
        ("Remote", "Distributed.", "unknown"),
        ("New York, NY", "Onsite.", "unknown"),
        ("Remote", "Any country welcome.", "yes"),
    ],
)
def test_nigeria_eligibility_40_plus_cases(location: str, description: str, expected: str) -> None:
    elig, ev = detect_nigeria_eligibility(location, description)
    assert elig == expected
    if expected in ("yes", "likely", "no"):
        assert ev is not None and len(ev) > 0
    else:
        assert ev is None


def test_enrich_job_extracts_tech_and_seniority() -> None:
    res = enrich_job(
        "Senior Backend Engineer",
        "Anywhere",
        "<p>We use Python, FastAPI, PostgreSQL, and Docker.</p>",
    )
    assert res.seniority == "senior"
    assert "Python" in res.tech_stack
    assert "FastAPI" in res.tech_stack
    assert "PostgreSQL" in res.tech_stack
    assert res.nigeria_eligibility == "yes"


def test_scam_detection() -> None:
    res = score_scam(
        "Data Entry",
        "Unknown",
        "<p>Contact us on Telegram only. Upfront fee required.</p>",
    )
    assert res.score >= 60
    assert "asks_for_upfront_fee" in res.flags
    assert "telegram_or_whatsapp_only" in res.flags


def test_fit_scoring_and_hard_filters() -> None:
    fit = score_fit(
        title="Senior Python Engineer",
        company_name="Acme",
        description_html="<p>FastAPI PostgreSQL</p>",
        tech_stack=["Python", "FastAPI", "PostgreSQL"],
        salary_usd_annual_est=100000,
        nigeria_eligibility="yes",
        posted_at=datetime.now(UTC),
        target_titles=["Python"],
        exclude_keywords=[],
        blocked_companies=[],
        tech_stack_priority=["Python", "FastAPI", "PostgreSQL"],
        min_salary=60000,
        strict_pay=True,
        require_nigeria_eligible=True,
    )
    assert fit.score >= 85
    assert fit.breakdown["title_match"] == 25

    blocked = score_fit(
        title="Senior Python Engineer",
        company_name="BadCo",
        description_html="<p>FastAPI</p>",
        tech_stack=["Python"],
        salary_usd_annual_est=100000,
        nigeria_eligibility="yes",
        posted_at=datetime.now(UTC),
        target_titles=["Python"],
        exclude_keywords=[],
        blocked_companies=["BadCo"],
        tech_stack_priority=["Python"],
        min_salary=60000,
        strict_pay=False,
        require_nigeria_eligible=False,
    )
    assert blocked.score == 0
