from app.services.normalizer import compute_dedupe_key, normalize_company
from app.services.sanitizer import sanitize_html


def test_sanitize_strips_scripts_and_iframes() -> None:
    dirty = '<p>Hello</p><script>alert(1)</script><iframe src="evil"></iframe>'
    clean = sanitize_html(dirty)
    assert "<script>" not in clean
    assert "<iframe" not in clean
    assert "<p>Hello</p>" in clean


def test_dedupe_key_normalizes_company_suffixes() -> None:
    k1 = compute_dedupe_key("Acme Inc", "Senior Backend Engineer", "Worldwide")
    k2 = compute_dedupe_key("Acme, LLC", "Senior Backend Engineer", "Remote")
    assert k1 == k2
    assert normalize_company("Acme Corp") == "acme"
