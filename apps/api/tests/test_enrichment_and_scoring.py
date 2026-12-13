from datetime import UTC, datetime

from app.services.enrichment import detect_nigeria_eligibility, enrich_job
from app.services.scoring import score_fit, score_scam


def test_nigeria_eligibility_rules() -> None:
    elig, ev = detect_nigeria_eligibility("Worldwide", "We hire globally.")
    assert elig == "yes"
    assert ev is not None

    elig_no, _ = detect_nigeria_eligibility("US Only", "Must reside in the US.")
    assert elig_no == "no"

    elig_unk, _ = detect_nigeria_eligibility("Remote", "Great engineering team.")
    assert elig_unk == "unknown"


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
