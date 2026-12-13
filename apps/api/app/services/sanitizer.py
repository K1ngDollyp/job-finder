import bleach

ALLOWED_TAGS = [
    "p",
    "br",
    "ul",
    "ol",
    "li",
    "strong",
    "b",
    "em",
    "i",
    "a",
    "h1",
    "h2",
    "h3",
    "h4",
    "code",
    "pre",
    "blockquote",
]
ALLOWED_ATTRIBUTES = {"a": ["href", "title"]}
MAX_DESCRIPTION_BYTES = 20 * 1024  # 20 KB storage budget cap


def sanitize_html(raw_html: str | None) -> str:
    """Sanitize untrusted job description HTML and cap at 20 KB."""
    if not raw_html:
        return ""
    cleaned = bleach.clean(
        raw_html,
        tags=ALLOWED_TAGS,
        attributes=ALLOWED_ATTRIBUTES,
        strip=True,
    )
    encoded = cleaned.encode("utf-8")
    if len(encoded) > MAX_DESCRIPTION_BYTES:
        cleaned = encoded[:MAX_DESCRIPTION_BYTES].decode("utf-8", errors="ignore")
    return str(cleaned)
