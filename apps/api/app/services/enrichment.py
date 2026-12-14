import re
from dataclasses import dataclass, field

TECH_ALIASES: dict[str, tuple[str, ...]] = {
    "Python": ("python", "django", "flask", "fastapi"),
    "Go": ("golang", " go "),
    "TypeScript": ("typescript",),
    "JavaScript": ("javascript",),
    "Node.js": ("node.js", "nodejs"),
    "React": ("react", "reactjs"),
    "Next.js": ("next.js", "nextjs"),
    "FastAPI": ("fastapi",),
    "PostgreSQL": ("postgresql", "postgres"),
    "Redis": ("redis",),
    "Docker": ("docker",),
    "Kubernetes": ("kubernetes", "k8s"),
    "AWS": ("aws", "amazon web services"),
    "GCP": ("gcp", "google cloud"),
    "LLM": ("llm", "large language model"),
    "RAG": (" rag ", "retrieval-augmented"),
    "LangChain": ("langchain",),
}

HTML_TAG_RE = re.compile(r"<[^>]+>")


@dataclass
class EnrichmentResult:
    seniority: str | None = None
    employment_type: str | None = None
    tech_stack: list[str] = field(default_factory=list)
    nigeria_eligibility: str = "unknown"  # yes|likely|unknown|no
    eligibility_evidence: str | None = None


def _strip_html(text: str) -> str:
    return HTML_TAG_RE.sub(" ", text)


def extract_tech_stack(text: str) -> list[str]:
    lowered = f" {text.lower()} "
    found: list[str] = []
    for canonical, aliases in TECH_ALIASES.items():
        if any(alias in lowered for alias in aliases):
            found.append(canonical)
    return found


def extract_seniority(title: str) -> str | None:
    t = title.lower()
    if any(k in t for k in ("staff", "principal", "distinguished")):
        return "staff"
    if any(k in t for k in ("senior", "sr.", "sr ", "lead")):
        return "senior"
    if any(k in t for k in ("junior", "jr.", "jr ", "entry", "intern")):
        return "junior"
    return "mid"


def extract_employment_type(text: str) -> str:
    t = text.lower()
    if "contract" in t or "freelance" in t:
        return "contract"
    if "part-time" in t or "part time" in t:
        return "part_time"
    return "full_time"


def detect_nigeria_eligibility(
    location_raw: str | None, description: str
) -> tuple[str, str | None]:
    """Determine Nigeria eligibility with evidence snippet; never guess yes."""
    combined = f"{location_raw or ''} | {_strip_html(description)}".strip()
    lowered = combined.lower()

    negative_phrases = (
        "us only",
        "usa only",
        "united states only",
        "uk only",
        "eu only",
        "canada only",
        "europe only",
        "north america only",
        "must be authorized to work in",
        "must reside in",
        "no visa sponsorship",
    )
    for phrase in negative_phrases:
        idx = lowered.find(phrase)
        if idx != -1:
            snippet = combined[max(0, idx - 25) : idx + len(phrase) + 35].strip()
            return "no", snippet

    yes_phrases = (
        "nigeria",
        "worldwide",
        "work from anywhere",
        "anywhere",
        "any country",
        "africa",
        "global remote",
        "remote global",
    )
    for phrase in yes_phrases:
        m = re.search(rf"\b{re.escape(phrase)}\b", lowered)
        if m:
            idx = m.start()
            snippet = combined[max(0, idx - 25) : idx + len(phrase) + 35].strip()
            return "yes", snippet

    likely_phrases = ("emea", "utc+1", "gmt+1", "cet", "european timezone")
    for phrase in likely_phrases:
        idx = lowered.find(phrase)
        if idx != -1:
            snippet = combined[max(0, idx - 25) : idx + len(phrase) + 35].strip()
            return "likely", snippet

    return "unknown", None


def enrich_job(
    title: str,
    location_raw: str | None,
    description_html: str,
    existing_emp_type: str | None = None,
) -> EnrichmentResult:
    plain = _strip_html(description_html)
    nigeria_elig, evidence = detect_nigeria_eligibility(location_raw, plain)
    return EnrichmentResult(
        seniority=extract_seniority(title),
        employment_type=existing_emp_type or extract_employment_type(f"{title} {plain[:500]}"),
        tech_stack=extract_tech_stack(f"{title} {plain}"),
        nigeria_eligibility=nigeria_elig,
        eligibility_evidence=evidence,
    )
