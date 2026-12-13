import re
from dataclasses import dataclass

CURRENCY_SYMBOLS = {
    "$": "USD",
    "US$": "USD",
    "£": "GBP",
    "€": "EUR",
    "CA$": "CAD",
    "A$": "AUD",
}

DEFAULT_FX_TO_USD = {
    "USD": 1.0,
    "GBP": 1.27,
    "EUR": 1.08,
    "CAD": 0.72,
    "AUD": 0.65,
}

PERIOD_MULTIPLIERS = {
    "year": 1,
    "yr": 1,
    "annum": 1,
    "annual": 1,
    "month": 12,
    "mo": 12,
    "week": 52,
    "wk": 52,
    "day": 260,
    "hour": 2080,
    "hr": 2080,
}

SALARY_PATTERN = re.compile(
    r"(?P<curr>US\$|CA\$|A\$|\$|£|€)?\s*"
    r"(?P<min>\d{1,3}(?:,\d{3})*(?:\.\d+)?|\d+(?:\.\d+)?)\s*(?P<min_k>[kK])?"
    r"(?:\s*[-–—to]+\s*(?P<curr2>US\$|CA\$|A\$|\$|£|€)?\s*"
    r"(?P<max>\d{1,3}(?:,\d{3})*(?:\.\d+)?|\d+(?:\.\d+)?)\s*(?P<max_k>[kK])?)?"
    r"(?:\s*(?P<code_curr>USD|GBP|EUR|CAD|AUD))?"
    r"(?:\s*/\s*|\s+per\s+)?(?P<period>year|yr|annum|annual|month|mo|week|wk|day|hour|hr)?",
    re.IGNORECASE,
)


@dataclass
class ParsedSalary:
    salary_min: float | None = None
    salary_max: float | None = None
    currency: str | None = None
    period: str | None = None
    usd_annual_est: int | None = None
    is_estimated: bool = False


def _parse_num(val: str, has_k: str | None) -> float:
    num = float(val.replace(",", ""))
    if has_k:
        num *= 1000.0
    return num


def parse_salary(text: str | None, fx_rates: dict[str, float] | None = None) -> ParsedSalary:
    """Parse salary strings like '$80k-$120k', '80,000 USD/yr', '£50/hr', '€4k/month'."""
    if not text:
        return ParsedSalary()

    rates = fx_rates or DEFAULT_FX_TO_USD
    for match in SALARY_PATTERN.finditer(text):
        curr_sym = match.group("curr") or match.group("curr2")
        code_curr = match.group("code_curr")
        if not curr_sym and not code_curr:
            continue

        currency = code_curr.upper() if code_curr else CURRENCY_SYMBOLS.get(curr_sym or "", "USD")
        s_min = _parse_num(match.group("min"), match.group("min_k"))
        s_max = (
            _parse_num(match.group("max"), match.group("max_k"))
            if match.group("max")
            else s_min
        )

        # Infer period if omitted, and normalize period aliases
        raw_period = (match.group("period") or "").lower()
        period_aliases = {
            "yr": "year",
            "annum": "year",
            "annual": "year",
            "mo": "month",
            "wk": "week",
            "hr": "hour",
        }
        if raw_period in PERIOD_MULTIPLIERS:
            period = period_aliases.get(raw_period, raw_period)
        elif s_min < 250:
            period = "hour"
        elif s_min < 15000:
            period = "month"
        else:
            period = "year"

        mult = PERIOD_MULTIPLIERS[period]
        fx = rates.get(currency, 1.0)
        mid = (s_min + s_max) / 2.0
        usd_annual = int(round(mid * mult * fx))
        is_est = currency != "USD" or period != "year"

        return ParsedSalary(
            salary_min=s_min,
            salary_max=s_max,
            currency=currency,
            period=period,
            usd_annual_est=usd_annual,
            is_estimated=is_est,
        )

    return ParsedSalary()
