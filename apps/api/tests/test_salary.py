from app.services.salary import parse_salary


def test_parse_salary_usd_k_range() -> None:
    res = parse_salary("Compensation: $80k-$120k per year")
    assert res.salary_min == 80000.0
    assert res.salary_max == 120000.0
    assert res.currency == "USD"
    assert res.period == "year"
    assert res.usd_annual_est == 100000
    assert res.is_estimated is False


def test_parse_salary_usd_comma() -> None:
    res = parse_salary("80,000 USD/yr")
    assert res.salary_min == 80000.0
    assert res.currency == "USD"
    assert res.period == "year"
    assert res.usd_annual_est == 80000


def test_parse_salary_gbp_hourly() -> None:
    res = parse_salary("£50/hr")
    assert res.salary_min == 50.0
    assert res.currency == "GBP"
    assert res.period == "hour"
    assert res.usd_annual_est is not None
    assert res.is_estimated is True


def test_parse_salary_eur_monthly() -> None:
    res = parse_salary("€4k/month")
    assert res.salary_min == 4000.0
    assert res.currency == "EUR"
    assert res.period == "month"
    assert res.is_estimated is True


def test_parse_salary_none() -> None:
    res = parse_salary("Competitive salary with great benefits")
    assert res.salary_min is None
    assert res.usd_annual_est is None
