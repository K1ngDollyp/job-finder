from dataclasses import dataclass, field
from datetime import UTC, datetime

from app.models.settings import DEFAULT_SCORING_WEIGHTS

SCAM_PHRASES: tuple[tuple[str, int, str], ...] = (
    ("upfront fee", 40, "asks_for_upfront_fee"),
    ("pay to apply", 40, "asks_for_upfront_fee"),
    ("registration fee", 40, "asks_for_upfront_fee"),
    ("telegram only", 25, "telegram_or_whatsapp_only"),
    ("whatsapp only", 25, "telegram_or_whatsapp_only"),
    ("no experience", 20, "no_experience_high_pay"),
    ("earn $", 15, "earn_x_daily_claim"),
)


@dataclass
class ScamResult:
    score: int = 0
    flags: list[str] = field(default_factory=list)


@dataclass
class FitResult:
    score: int = 0
    breakdown: dict[str, int] = field(default_factory=dict)


def score_scam(title: str, company_name: str, description_html: str) -> ScamResult:
    """Compute rule-based scam_score (0-100) and scam_flags."""
    text = f"{title} {description_html}".lower()
    score = 0
    flags: list[str] = []

    for phrase, points, flag in SCAM_PHRASES:
        if phrase in text and flag not in flags:
            score += points
            flags.append(flag)

    if len(description_html.strip()) < 80:
        score += 20
        flags.append("vague_short_description")

    if company_name.strip().lower() in ("unknown", "confidential", ""):
        score += 15
        flags.append("missing_company_name")

    return ScamResult(score=min(100, score), flags=flags)


def score_fit(
    *,
    title: str,
    company_name: str,
    description_html: str,
    tech_stack: list[str],
    salary_usd_annual_est: int | None,
    nigeria_eligibility: str,
    posted_at: datetime | None,
    target_titles: list[str],
    exclude_keywords: list[str],
    blocked_companies: list[str],
    tech_stack_priority: list[str],
    min_salary: int,
    strict_pay: bool,
    require_nigeria_eligible: bool,
    weights: dict[str, int] | None = None,
) -> FitResult:
    """Compute fit_score (0-100) with explainable fit_breakdown."""
    w = weights or DEFAULT_SCORING_WEIGHTS
    lower_title = title.lower()
    lower_text = f"{title} {description_html}".lower()

    # Hard filters
    if any(c.lower() == company_name.lower() for c in blocked_companies):
        return FitResult(score=0, breakdown={"hard_filter": 0})
    if any(kw.lower() in lower_text for kw in exclude_keywords if kw):
        return FitResult(score=0, breakdown={"hard_filter": 0})
    if require_nigeria_eligible and nigeria_eligibility == "no":
        return FitResult(score=0, breakdown={"hard_filter": 0})
    if strict_pay and salary_usd_annual_est is not None and salary_usd_annual_est < min_salary:
        return FitResult(score=0, breakdown={"hard_filter": 0})

    breakdown: dict[str, int] = {}

    # Title match
    title_w = w.get("title_match", 25)
    breakdown["title_match"] = (
        title_w if any(t.lower() in lower_title for t in target_titles if t) else 0
    )

    # Tech stack overlap
    tech_w = w.get("tech_stack", 25)
    if tech_stack_priority:
        matches = sum(1 for t in tech_stack_priority if t in tech_stack)
        ratio = matches / len(tech_stack_priority)
        breakdown["tech_stack"] = min(tech_w, int(round(ratio * tech_w)))
    else:
        breakdown["tech_stack"] = 0

    # Pay vs min
    pay_w = w.get("pay_vs_min", 15)
    if salary_usd_annual_est is None:
        breakdown["pay_vs_min"] = pay_w // 3
    elif salary_usd_annual_est >= min_salary:
        breakdown["pay_vs_min"] = pay_w
    else:
        breakdown["pay_vs_min"] = 0

    # Region / Nigeria
    reg_w = w.get("region_nigeria", 15)
    if nigeria_eligibility == "yes":
        breakdown["region_nigeria"] = reg_w
    elif nigeria_eligibility == "likely":
        breakdown["region_nigeria"] = int(round(reg_w * 0.7))
    elif nigeria_eligibility == "unknown":
        breakdown["region_nigeria"] = int(round(reg_w * 0.3))
    else:
        breakdown["region_nigeria"] = 0

    # Recency
    rec_w = w.get("recency", 5)
    if posted_at:
        age_days = (datetime.now(UTC) - posted_at.replace(tzinfo=UTC)).days
        breakdown["recency"] = rec_w if age_days <= 3 else (rec_w // 2 if age_days <= 14 else 0)
    else:
        breakdown["recency"] = rec_w // 2

    # Base points for timezone/seniority/company_quality
    breakdown["timezone"] = w.get("timezone", 5)
    breakdown["seniority"] = w.get("seniority", 5)
    breakdown["company_quality"] = w.get("company_quality", 5)

    total = min(100, sum(breakdown.values()))
    return FitResult(score=total, breakdown=breakdown)
